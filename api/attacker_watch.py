"""Attacker wallet movement monitor — TeloXLife incident 2026-08-18.

Watches the thief's known wallets every 3 minutes. If any balance changes,
emails the admin with direction/amounts and (when discoverable) destination
addresses, and appends everything to attacker_watch.log.

Run as systemd service telox-attacker-watch.service.
"""
import json
import os
import time
import requests
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE, "attacker_watch_state.json")
LOG_FILE = os.path.join(BASE, "attacker_watch.log")
CHECK_INTERVAL = 180

BSC_HOSTS = [
    "https://bsc-dataseed.binance.org",
    "https://bsc-dataseed1.defibit.io",
    "https://bsc-dataseed1.ninicoin.io",
    "https://bsc-rpc.publicnode.com",
]
BSC_USDT = "0x55d398326f99059fF775485246999027B3197955"
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
TRON_FULLNODE = "https://tron-rpc.publicnode.com"
TRON_USDT_HEX = "41a614f803b6fd780986a42c78ec9c7f77e6ded13c"
TRONSCAN = "https://apilist.tronscanapi.com"
USDT_TRC20 = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"
IC3 = "3cb7e62735284427ab7f3734de97f113"

# Balance-watched wallets (the attacker's own addresses). Hop/aggregator
# wallets are intentionally NOT balance-watched — their balances churn
# constantly with third-party traffic and would only generate noise.
WALLETS = {
    "BSC-attacker": {"chain": "bsc", "address": "0x52a87e6670ba9354a5c9f09ddc27ac1d3a89d36e"},
    "TRON-attacker": {"chain": "tron", "address": "TGjrLBxiMws5RosDguzsJBduMXpCjTjmae"},
    "TRON-old-corp": {"chain": "tron", "address": "TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu"},
    # Consolidation address confirmed by Binance support 2026-08-19 (holds both
    # the TRON and BSC stolen funds plus other victims' USDT).
    "BSC-consolidation": {"chain": "bsc", "address": "0x286b09de19ce2bd5ed2b96d6798ebd15c8cdad4f"},
    # Hop addresses the attacker started distributing through on 2026-08-20.
    "BSC-hop1": {"chain": "bsc", "address": "0xd4293e86fd7d77aa8a8bb90fd472e51a2c912dad"},
    "BSC-hop2": {"chain": "bsc", "address": "0xdceffd4d022ab79165ab25dda9403d2fc4912dad"},
}

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58_to_hex(a):
    n = 0
    for c in a:
        n = n * 58 + ALPHABET.index(c)
    b = n.to_bytes(25, "big")
    return b[:-4].hex()


def bsc_rpc(method, params):
    for h in BSC_HOSTS:
        try:
            r = requests.post(
                h,
                json={"jsonrpc": "2.0", "method": method, "params": params, "id": 1},
                headers={"Content-Type": "application/json"},
                timeout=10,
            )
            j = r.json()
            if "result" in j:
                return j["result"]
        except Exception:
            pass
    return None


def bsc_usdt(addr):
    sel = "0x70a08231" + addr[2:].lower().rjust(64, "0")
    v = bsc_rpc("eth_call", [{"to": BSC_USDT, "data": sel}, "latest"])
    return int(v, 16) / 1e18 if v else None


def bsc_bnb(addr):
    v = bsc_rpc("eth_getBalance", [addr, "latest"])
    return int(v, 16) / 1e18 if v else None


def tron_usdt(addr):
    try:
        hx = "41" + b58_to_hex(addr)[2:]
        r = requests.post(
            TRON_FULLNODE + "/wallet/triggerconstantcontract",
            json={
                "contract_address": TRON_USDT_HEX,
                "function_selector": "balanceOf(address)",
                "parameter": hx[2:].rjust(64, "0"),
                "owner_address": TRON_USDT_HEX,
            },
            timeout=12,
        )
        return int(r.json()["constant_result"][0], 16) / 1e6
    except Exception:
        return None


def tron_trx(addr):
    try:
        hx = "41" + b58_to_hex(addr)[2:]
        r = requests.post(
            TRON_FULLNODE + "/wallet/getaccount", json={"address": hx}, timeout=12
        )
        return r.json().get("balance", 0) / 1e6
    except Exception:
        return None


def log(msg):
    line = f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass


def send_alert(subject, body):
    try:
        import email_utils
        to = os.getenv("ADMIN_EMAIL", "")
        if to:
            ok = email_utils.send_email(to, subject, body, content_type="text/plain")
            log(f"ALERT EMAIL -> {to}: {'sent' if ok else 'FAILED'} | {subject}")
    except Exception as e:
        log(f"alert email error: {e}")


def get_balances():
    out = {}
    for name, w in WALLETS.items():
        if w["chain"] == "bsc":
            out[name] = {"usdt": bsc_usdt(w["address"]), "bnb": bsc_bnb(w["address"])}
        else:
            out[name] = {"usdt": tron_usdt(w["address"]), "trx": tron_trx(w["address"])}
    return out


def find_bsc_destinations(addr, blocks=600):
    dests = []
    tip_r = bsc_rpc("eth_blockNumber", [])
    if not tip_r:
        return dests
    tip = int(tip_r, 16)
    from_block = max(0, tip - blocks)
    try:
        logs = bsc_rpc("eth_getLogs", [{
            "fromBlock": hex(from_block),
            "toBlock": "latest",
            "address": BSC_USDT,
            "topics": [TRANSFER_TOPIC, "0x" + "0" * 24 + addr[2:].lower()],
        }])
        for lg in (logs or []):
            amt = int(lg["data"], 16) / 1e18
            to = "0x" + lg["topics"][2][-40:]
            dests.append(f"{amt:.2f} USDT -> {to} (tx {lg['transactionHash']})")
    except Exception as e:
        log(f"bsc destination scan error: {e}")
    return dests


def find_tron_destinations(addr):
    dests = []
    try:
        r = requests.get(
            f"{TRONSCAN}/api/token_trc20/transfers",
            params={
                "contract_address": USDT_TRC20,
                "relatedAddress": addr,
                "limit": "10",
                "start": "0",
                "sort": "-timestamp",
            },
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=12,
        )
        for t in (r.json().get("token_transfers") or []):
            if t.get("from_address") == addr:
                amt = int(t.get("quant", "0")) / 1e6
                to = t.get("to_address", "")
                dests.append(f"{amt:.2f} USDT -> {to} (tx {t.get('transaction_id', '')})")
    except Exception as e:
        log(f"tron destination scan error: {e}")
    return dests


def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(st):
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(st, f, indent=1)
    except Exception as e:
        log(f"state save failed: {e}")


def check_once():
    state = load_state()
    bal = get_balances()
    changed = []
    for name, cur in bal.items():
        prev = state.get(name) or {}
        for k in ("usdt", "bnb", "trx"):
            c, p = cur.get(k), prev.get(k)
            if c is None or p is None:
                continue
            if abs(c - p) > max(0.001, p * 0.0005):
                changed.append(f"{name}.{k}: {p:,.4f} -> {c:,.4f}")
    save_state(bal)
    summary = {k: {kk: (round(vv, 4) if vv is not None else None) for kk, vv in v.items()} for k, v in bal.items()}
    log("checked: " + json.dumps(summary))
    if changed:
        body = "ATTACKER WALLET MOVEMENT DETECTED\n\n" + "\n".join(changed)
        for name in sorted({c.split(".")[0] for c in changed}):
            w = WALLETS[name]
            ds = find_bsc_destinations(w["address"]) if w["chain"] == "bsc" else find_tron_destinations(w["address"])
            if ds:
                body += f"\n\nRecent {name} outgoing:\n" + "\n".join(ds[:10])
        body += (
            "\n\nACTIONS: if funds moved to an exchange, send the freeze request NOW — "
            "BSC/Binance-peg USDT: security@binance.com; TRC-20 USDT: legal@tether.to. "
            f"Quote IC3 submission {IC3} and the incident tx hashes."
        )
        send_alert("[SECURITY] Attacker wallet movement", body)
    return changed


def main():
    log("attacker watch started")
    while True:
        try:
            check_once()
        except Exception as e:
            log(f"check error: {e}")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
