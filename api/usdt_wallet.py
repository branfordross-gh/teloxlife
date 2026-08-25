import uuid
import os
import json
import requests
import threading
import time
import hashlib
from decimal import Decimal
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Body, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import func
import database, models, schemas

usdt_router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

WALLET_API_URL = os.getenv("WALLET_API_URL", "https://crypto.teloxlife.com")
CORPORATE_WALLET_INDEX = 6             # HD derivation index for TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu
CORPORATE_WALLET_ADDRESS = "TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu"

# BEP-20 (BSC) network constants
BSC_RPC_URL = os.getenv("BSC_RPC_URL", "https://bsc-rpc.publicnode.com")
BEP20_USDT_CONTRACT = "0x55d398326f99059fF775485246999027B3197955"
BEP20_USDT_DECIMALS = 18
BSC_CHAIN_ID = 56
# Corporate BEP-20 wallet derived from the same master mnemonic at index 6
CORPORATE_BEP20_WALLET_INDEX = 6
CORPORATE_BEP20_WALLET_ADDRESS = "0x1D30e1F7B3E5EC6F061A1B463e0dEe4b12A10174"
# ── NEW corporate RECEIVE addresses (Trust Wallet) — non-custodial flow ──
# After the 2026-08-18 theft, all NEW member payments are instructed to these
# external addresses. The old CORPORATE_* addresses above remain wired to the
# historical sync/monitoring only and must never be shown for new payments.

# ── Gateway auth (2026-08-23): wallet-backend middleware requires X-Internal-Key ──
_GATEWAY_KEY = os.getenv("WALLET_API_KEY", "")
_original_requests_request = requests.request

def _authed_request(method, url, **kwargs):
    try:
        if _GATEWAY_KEY and isinstance(url, str) and ("crypto.teloxlife.com" in url or (WALLET_API_URL and WALLET_API_URL in str(url))):
            _h = dict(kwargs.pop("headers", None) or {})
            _h.setdefault("X-Internal-Key", _GATEWAY_KEY)
            kwargs["headers"] = _h
    except Exception:
        pass
    return _original_requests_request(method, url, **kwargs)

requests.request = _authed_request
requests.get = lambda url, **kw: _authed_request("GET", url, **kw)
requests.post = lambda url, **kw: _authed_request("POST", url, **kw)

CORPORATE_TRC20_RECEIVE_ADDRESS = "TRNAuBVh2CRSuLAnYBd5mqDp1McEEKSrBE"
CORPORATE_BEP20_RECEIVE_ADDRESS = "0xf4dfCCe9043DbD0faaab7766D5Dde26274CFc73c"
# New-mnemonic custodial corporate (gateway index 6) — internal sweeps/payouts.
_NEW_CORP_TRC20 = "TRNAuBVh2CRSuLAnYBd5mqDp1McEEKSrBE"
_NEW_CORP_BEP20 = "0xf4dfCCe9043DbD0faaab7766D5Dde26274CFc73c"
BSCSCAN_TX_URL = "https://bscscan.com/tx/"
# Minimum on-chain amount worth recording/monitoring. Tiny "dust" transfers
# (address-poisoning spam, usually a few micro-USDT) are ignored to keep the
# ledger and admin history free of noise.
MIN_TRACKED_USDT_AMOUNT = Decimal("0.01")
# Test transactions that must never appear in the corporate ledger (skipped by
# the corporate transfer sync so they cannot be re-added after removal).
IGNORED_CORPORATE_TX_HASHES = {
    "346254b4ecaea26d31b2f28db5f65279c668dceeae4e6078b8ada60cb93cb5e2",
}
# Incoming USDT deposits below this amount are flagged as suspicious
# (possible address-poisoning / dust spam). Legit deposits are >= $100 except
# fees or fractional parts of a transaction.
SUSPICIOUS_DEPOSIT_AMOUNT = Decimal("10.00")

# ── Ledger feed sources ──
# Tronscan (keyless) is used as the corporate-ledger indexer so USDT (TRC-20)
# and native TRX flows keep being recorded even when TronGrid is unreachable
# or IP-blocked for this server. An optional TronGrid API key lifts the
# anonymous-tier IP quota when set.
TRONSCAN_API = os.getenv("TRONSCAN_API", "https://apilist.tronscanapi.com")
TRONGRID_API_KEY = os.getenv("TRONGRID_API_KEY", "")
# Native-coin dust thresholds for the corporate accounting feed.
MIN_NATIVE_TRX_AMOUNT = Decimal("0.1")      # TRX
MIN_NATIVE_BNB_AMOUNT = Decimal("0.0001")   # BNB
# Native BNB block-scan cursor (self-indexed via our BSC RPC; no keyless BSC
# history API is available).
_BSC_CORP = CORPORATE_BEP20_WALLET_ADDRESS.lower()
_BNB_SCAN_CURSOR_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "bnb_native_scan_cursor.json"
)
_BNB_FIRST_RUN_BACKFILL_BLOCKS = 20000   # ≈15h at 3s/block
_BNB_MAX_BLOCKS_PER_PASS = 400           # small steady passes; cursor resumes
# Rotating public BSC RPC endpoints so a single flaky endpoint (publicnode
# read-timeouts) cannot stall the corporate BNB ledger scan.
BSC_RPC_URLS = [
    "https://bsc.blockrazor.xyz",
    "https://1rpc.io/bnb",
    "https://bsc-dataseed.binance.org",
    "https://bsc-dataseed1.defibit.io",
    "https://bsc-dataseed1.ninicoin.io",
    BSC_RPC_URL,
    "https://bsc-mainnet.public.blastapi.io",
]
_bsc_rpc_rotate_idx = 0


def _trongrid_headers() -> dict:
    """Auth headers for TronGrid/Tronscan (empty when no API key is set)."""
    return {"TRON-PRO-API-KEY": TRONGRID_API_KEY} if TRONGRID_API_KEY else {}


def _tx_network(tx) -> str:
    """Return the network ('BEP-20' or 'TRC-20') for a tx dict.

    Same heuristic as the admin USDT transaction list: the description carries
    the network tag for on-chain rows; DB rows default to TRC-20.
    """
    return "BEP-20" if (tx.get("description") or "").find("BEP-20") != -1 else "TRC-20"


# ── USDT maintenance mode ──
# Toggle: create/remove the flag file — takes effect immediately, no restart.
USDT_MAINTENANCE_FLAG = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "USDT_MAINTENANCE"
)
USDT_MAINTENANCE_MSG = (
    "We are upgrading the USDT system to serve you better. Deposits, withdrawals "
    "and USDT-wallet payments are being re-enabled progressively. You can already "
    "request your new upgraded wallet (TRC-20 or BEP-20) from the Wallet tab — free "
    "for existing members. Product purchases with Cash Wallet remain fully available. "
    "Thank you for your patience."
)


def usdt_maintenance_active() -> bool:
    try:
        return os.path.exists(USDT_MAINTENANCE_FLAG)
    except Exception:
        return False


def usdt_maintenance_guard():
    """Raise 503 when USDT maintenance mode is on. Add at the top of any
    member-facing USDT money-movement endpoint."""
    if usdt_maintenance_active():
        raise HTTPException(status_code=503, detail=USDT_MAINTENANCE_MSG)


# ── Gateway (crypto.teloxlife.com) shared-key auth ──
# The wallet gateway signs on-chain transactions and only accepts calls that
# carry X-Internal-Key. Patch requests.get/post so every call whose URL points
# at the gateway automatically includes the key (applies to main.py too, which
# imports this module). External APIs are untouched.


def _fetch_gcp_secret(name: str):
    """Fetch a secret value from Google Secret Manager using the VM's attached
    service account (metadata-server token). Returns None when unavailable."""
    try:
        tok_r = requests.get(
            "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token",
            headers={"Metadata-Flavor": "Google"},
            timeout=5,
        )
        tok = tok_r.json()["access_token"]
        r = requests.get(
            f"https://secretmanager.googleapis.com/v1/projects/{GCP_PROJECT_ID}/secrets/{name}/versions/latest:access",
            headers={"Authorization": f"Bearer {tok}"},
            timeout=10,
        )
        if r.status_code == 200:
            import base64
            return base64.b64decode(r.json()["payload"]["data"]).decode()
        print(f"_fetch_gcp_secret {name}: HTTP {r.status_code}")
    except Exception as e:
        print(f"_fetch_gcp_secret {name}: {e}")
    return None


# Custodial secrets are stored in Google Secret Manager (not in .env). They are
# loaded once at boot into the process environment; .env values (if any) win.
GCP_PROJECT_ID = "project-531f4102-858f-46b7-863"
for _secret_env, _secret_name in (
    # ("MASTER_MNEMONIC", "telox-master-mnemonic"),  # SECURITY: mnemonic must never load on the web tier
    ("GATEWAY_API_KEY", "telox-gateway-internal-key"),
):
    if not os.getenv(_secret_env):
        _val = _fetch_gcp_secret(_secret_name)
        if _val:
            os.environ[_secret_env] = _val
            print(f"loaded {_secret_env} from Secret Manager")

GATEWAY_API_KEY = os.getenv("GATEWAY_API_KEY", "")
_orig_requests_get, _orig_requests_post = requests.get, requests.post


def _is_gateway_url(url) -> bool:
    return isinstance(url, str) and url.startswith(WALLET_API_URL)


def _with_gw_key(kwargs: dict) -> dict:
    headers = dict(kwargs.pop("headers", None) or {})
    headers["X-Internal-Key"] = GATEWAY_API_KEY
    kwargs["headers"] = headers
    return kwargs


def _patched_requests_get(url, *args, **kwargs):
    if _is_gateway_url(url) and GATEWAY_API_KEY:
        kwargs = _with_gw_key(kwargs)
    return _orig_requests_get(url, *args, **kwargs)


def _patched_requests_post(url, *args, **kwargs):
    if _is_gateway_url(url) and GATEWAY_API_KEY:
        kwargs = _with_gw_key(kwargs)
    return _orig_requests_post(url, *args, **kwargs)


requests.get = _patched_requests_get
requests.post = _patched_requests_post


def _fetch_trc20_usdt(addr: str) -> list:
    """Return normalised incoming+outgoing USDT (TRC-20) transfers for a TRON
    address. Prefers the keyless Tronscan indexer and falls back to TronGrid
    with the optional API-key header. Returns [] when both are unreachable."""
    addr = addr or CORPORATE_WALLET_ADDRESS
    try:
        resp = requests.get(
            f"{TRONSCAN_API}/api/token_trc20/transfers",
            params={
                "contract_address": "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t",
                "relatedAddress": addr,
                "limit": "50",
                "start": "0",
                "sort": "-timestamp",
            },
            headers=_trongrid_headers(),
            timeout=15,
        )
        if resp.status_code == 200 and resp.json().get("token_transfers"):
            out = []
            for t in resp.json().get("token_transfers", []):
                token = t.get("tokenInfo", {})
                if str(token.get("tokenAbbr", "")).upper() != "USDT":
                    continue
                try:
                    decimals = int(token.get("tokenDecimal") or 6)
                except Exception:
                    decimals = 6
                out.append({
                    "transaction_id": t.get("transaction_id"),
                    "from": t.get("from_address") or "",
                    "to": t.get("to_address") or "",
                    "value": t.get("quant", "0"),
                    "token_info": {"symbol": "USDT", "decimals": decimals},
                })
            if out:
                return out
    except Exception as e:
        print(f"_fetch_trc20_usdt: Tronscan error: {e}")
    for attempt in (1, 2):
        try:
            resp = requests.get(
                f"https://api.trongrid.io/v1/accounts/{addr}/transactions/trc20"
                f"?only_confirmed=true&limit=200",
                headers=_trongrid_headers(),
                timeout=12,
            )
            if resp.status_code == 429:
                time.sleep(3)
                continue
            if resp.status_code == 200:
                return resp.json().get("data", [])
            print(f"_fetch_trc20_usdt: TronGrid HTTP {resp.status_code}")
            return []
        except Exception as e:
            print(f"_fetch_trc20_usdt: TronGrid error: {e}")
            return []
    return []


def is_suspicious_deposit(t) -> bool:
    """A low-value incoming transfer to the corporate/member wallet is treated as
    suspicious (address-poisoning/dust spam) and marked in the admin UI."""
    if t.amount is None or t.amount >= SUSPICIOUS_DEPOSIT_AMOUNT:
        return False
    desc = (t.description or "").lower()
    incoming_ext = t.tx_type == "external_transfer" and "incoming" in desc
    return t.tx_type == "deposit" or incoming_ext

# External withdrawal (outside to member's designated wallet) flat fees
EXTERNAL_FEE_FIRST = Decimal("5.00")   # First external withdrawal or new wallet
EXTERNAL_FEE_SUBSEQUENT = Decimal("3.00")  # Subsequent external withdrawals
MIN_EXTERNAL_WITHDRAWAL_AMOUNT = Decimal("100")  # Min $100 USDT balance to withdraw externally

# ── Payout & treasury policy (2026-08-25) ──
# Outgoing USDT < ADMIN_APPROVAL_WITHDRAWAL_MIN is auto-paid; >= the threshold
# is reserved and lands in the admin USDT-withdrawals pending list for approval.
# The disclosed corporate wallet keeps a small operating float; anything above
# SWEEP_THRESHOLD_USDT is moved to the secured Trust Wallet (SECURED_SWEEP_DEST).
ADMIN_APPROVAL_WITHDRAWAL_MIN = Decimal("1000")
SECURED_SWEEP_DEST = os.getenv("SECURED_SWEEP_DEST", "0xeD1cB506Ae20cd3EBEd85422Ae39C2282f8f8247")
TRC20_SWEEP_DEST = os.getenv("TRC20_SWEEP_DEST", "")   # TRON address of the secured wallet (set to enable TRC-20 sweeps)
SWEEP_THRESHOLD_USDT = Decimal(os.getenv("SWEEP_THRESHOLD_USDT", "2000"))
SWEEP_FLOAT_USDT = Decimal(os.getenv("SWEEP_FLOAT_USDT", "1500"))

# Internal on-chain payout (inside TeloX) fee structure
INTERNAL_TELOX_FEE_PCT = Decimal("0.05")       # 5% to TeloX
INTERNAL_CENTER_HEAD_FEE_PCT = Decimal("0.03")  # 3% to Center Head
INTERNAL_TX_COST_PCT = Decimal("0.00")          # 0% (unpublished 2% fee removed)
INTERNAL_TOTAL_FEE_PCT = INTERNAL_TELOX_FEE_PCT + INTERNAL_CENTER_HEAD_FEE_PCT + INTERNAL_TX_COST_PCT  # 8% total

# Auto-issue wallet minimum cash balance requirement
MIN_CASH_WALLET_FOR_USDT_WALLET = Decimal("500.00")

# ── Wallet issuance economics (2026-08-19 redesign, post-incident) ──
# A fresh custodial wallet costs the member $110 total:
#   $10 house fee (retained by the company)
#   $50 native gas funded on-chain to the new wallet (BNB for BEP-20, TRX for TRC-20)
#   $50 USDT credited to the member's internal crypto ledger
# Payment is cash-first; the member covers any shortfall with external USDT sent
# from their registered sender address (matched on-chain by sender). Members who
# already held a wallet before the incident (old/frozen/retired) get a free
# re-issue with free gas — incident remediation, never double-charged.
WALLET_ISSUANCE_TOTAL = Decimal("110.00")        # total member cost for a fresh wallet
WALLET_ISSUANCE_HOUSE_FEE = Decimal("10.00")     # retained as company revenue
WALLET_ISSUANCE_GAS_USD = Decimal("50.00")       # native gas funded on-chain (BNB/TRX)
WALLET_ISSUANCE_USDT_CREDIT = Decimal("50.00")   # credited to member crypto_wallet ledger

# BEP-20 BNB gas setup (legacy auto-issue flow, kept for backward compatibility).
# $75 is deducted from the member's cash wallet; 10% ($7.50) is the processing fee;
# $45 is converted to BNB at the live price and sent to the new BEP-20 wallet so
# the member can pay BSC gas fees to transact USDT (extra margin absorbs BNB swings).
BNB_SETUP_FEE = Decimal("75.00")
BNB_SETUP_PROCESSING_PCT = Decimal("0.10")
BNB_SETUP_BNB_USD_AMOUNT = Decimal("45.00")

# 2-step external withdrawal routing (corporate → member custodial wallet → external).
# A flat gas/processing fee is charged per external withdrawal on top of the flat
# withdrawal fee. When the member's custodial wallet lacks native gas to broadcast
# the final hop, the corporate wallet funds it (TRX/BNB) — covered by the flat gas fee.
GAS_FEE_TRC20_USDT = Decimal("7.00")          # flat gas fee per TRC-20 external withdrawal
GAS_FEE_BEP20_USDT = Decimal("1.50")          # flat gas fee per BEP-20 external withdrawal
GAS_FUND_TRC20_MIN_TRX = 45                   # fund 45 TRX if member TRC-20 wallet holds < 45 TRX
GAS_FUND_TRC20_TRX = 45
GAS_FUND_BEP20_MIN_BNB = Decimal("0.0005")    # fund 0.001 BNB if member BEP-20 wallet holds < 0.0005 BNB
GAS_FUND_BEP20_BNB = Decimal("0.001")

def get_or_create_wallet(invoice_id: str, network: str = "TRC-20") -> dict:
    """Generate a wallet via the gateway, recovering the existing address when the
    invoice was already created in a prior attempt whose response was lost
    (gateway returns 400 'Invoice ID already exists' on retry).
    network: 'TRC-20' (Tron) or 'BEP-20' (BSC)."""
    if network == "BEP-20":
        generate_url = f"{WALLET_API_URL}/wallet/bep20/generate"
        invoices_url = f"{WALLET_API_URL}/wallet/bep20/invoices?status=pending&limit=1000"
    else:
        generate_url = f"{WALLET_API_URL}/wallet/generate"
        invoices_url = f"{WALLET_API_URL}/wallet/invoices?status=pending&limit=1000"
    try:
        resp = requests.post(
            generate_url,
            json={"amount": 1.0, "invoice_id": invoice_id},
            timeout=15
        )
    except Exception as e:
        raise RuntimeError(f"Failed to reach wallet API: {e}")
    if resp.status_code == 201:
        return resp.json()
    if resp.status_code == 400 and "already exists" in (resp.text or "").lower():
        try:
            list_resp = requests.get(
                invoices_url,
                timeout=15
            )
            if list_resp.status_code == 200:
                invoices = list_resp.json()
                if isinstance(invoices, list):
                    for inv in invoices:
                        if inv.get("invoice_id") == invoice_id and inv.get("address"):
                            return {
                                "address": inv["address"],
                                "derivation_index": inv.get("derivation_index"),
                            }
        except Exception:
            pass
        raise RuntimeError(f"Wallet invoice already exists but could not be recovered for {invoice_id}")
    raise RuntimeError(f"Wallet API error: {resp.text}")

def get_current_member(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    from jose import JWTError, jwt
    from fastapi.security import OAuth2PasswordBearer
    SECRET_KEY = os.getenv("SECRET_KEY", "telox-secret-key-change-in-production")
    ALGORITHM = "HS256"
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except Exception:
        raise credentials_exception
    member = db.query(models.Member).filter(models.Member.email == email).first()
    if member is None:
        raise credentials_exception
    return member

def is_admin(member: models.Member) -> bool:
    return member.is_admin or member.email == "branfordross@gmail.com"

def get_trx_price_usdt() -> float:
    try:
        resp = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=tron&vs_currencies=usd", timeout=5)
        if resp.status_code == 200:
            return float(resp.json().get("tron", {}).get("usd", 0.13))
    except Exception:
        pass
    return 0.13

def get_bnb_price_usdt() -> float:
    """Return current BNB/USD price (float), falling back to a default on error."""
    try:
        resp = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=binancecoin&vs_currencies=usd", timeout=5)
        if resp.status_code == 200:
            return float(resp.json().get("binancecoin", {}).get("usd", 600.0))
    except Exception:
        pass
    return 600.0

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

def base58_to_hex(b58_addr: str) -> str:
    num = 0
    for char in b58_addr:
        if char not in ALPHABET:
            raise ValueError(f"Invalid character {char} in Base58 address")
        num = num * 58 + ALPHABET.index(char)

    b = num.to_bytes(25, byteorder='big')
    checksum = b[-4:]
    data = b[:-4]

    h1 = hashlib.sha256(data).digest()
    h2 = hashlib.sha256(h1).digest()
    if h2[:4] != checksum:
        raise ValueError("Invalid TRON address checksum")

    return data.hex()

def check_address_has_usdt(address: str) -> bool:
    try:
        if not address or len(address) != 34 or address[0] != "T":
            return False
        hex_addr = base58_to_hex(address)
        raw_addr = hex_addr[2:]
        parameter = raw_addr.rjust(64, '0')
        # Call triggerconstantcontract to check balanceOf USDT
        resp = requests.post(
            'https://api.trongrid.io/wallet/triggerconstantcontract',
            json={
                'contract_address': '41a614f803b6fd780986a42c78ec9c7f77e6ded13c',  # TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t in hex
                'function_selector': 'balanceOf(address)',
                'parameter': parameter,
                'owner_address': '41a614f803b6fd780986a42c78ec9c7f77e6ded13c'
            },
            timeout=3
        )
        if resp.status_code == 200:
            resJson = resp.json()
            if 'constant_result' in resJson and len(resJson['constant_result']) > 0:
                hexVal = resJson['constant_result'][0]
                return int(hexVal, 16) > 0
    except Exception:
        pass
    return False

def get_external_withdrawal_fee(db: Session, member_id) -> Decimal:
    """Calculate flat fee for external withdrawal.
    - First external withdrawal or first time to existing wallet: $5.00
    - Subsequent external withdrawals: $3.00"""
    # Check if this member has had any completed external withdrawal before
    prev_count = db.query(models.UsdtTransaction).filter(
        models.UsdtTransaction.member_id == member_id,
        models.UsdtTransaction.tx_type == "withdrawal",
        models.UsdtTransaction.status == "completed"
    ).count()
    if prev_count > 0:
        return EXTERNAL_FEE_SUBSEQUENT  # $3.00
    return EXTERNAL_FEE_FIRST  # $5.00


def format_dt(dt):
    from datetime import timezone
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()

@usdt_router.get("/api/wallet/usdt-withdraw-fee")
def get_usdt_withdraw_fee(address: Optional[str] = None, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    fee = get_external_withdrawal_fee(db, current_user.id)
    return {
        "fee_usdt": float(fee),
        "min_withdrawal": float(MIN_EXTERNAL_WITHDRAWAL_AMOUNT),
        "internal_fee_pct": float(INTERNAL_TOTAL_FEE_PCT * 100),  # 8%
        "internal_telox_pct": float(INTERNAL_TELOX_FEE_PCT * 100),  # 5%
        "internal_center_pct": float(INTERNAL_CENTER_HEAD_FEE_PCT * 100),  # 3%
        "internal_tx_pct": float(INTERNAL_TX_COST_PCT * 100),  # 0%
        "gas_fee_trc20": float(GAS_FEE_TRC20_USDT),  # flat gas fee per TRC-20 external withdrawal
        "gas_fee_bep20": float(GAS_FEE_BEP20_USDT),  # flat gas fee per BEP-20 external withdrawal
        "two_step_routing": True  # external transfers always route corporate → member wallet → external
    }


def _get_trx_balance(address: str):
    """Return TRX balance (float) for a Tron address via TronGrid, or None on error."""
    if not address or not address.startswith("T"):
        return None
    try:
        resp = requests.get(f"https://api.trongrid.io/v1/accounts/{address}", timeout=6)
        if resp.status_code == 200:
            data = (resp.json() or {}).get("data") or []
            if data:
                return float(data[0].get("balance", 0)) / 1_000_000
    except Exception as e:
        print(f"[GAS] TRX balance check failed for {address}: {e}")
    return None


def member_wallet_gas_info(member, network: str) -> dict:
    """Return {'needed': bool, 'address': str, 'fund_amount': float} describing whether the
    member's custodial wallet needs native-gas funding to broadcast the step-2 hop."""
    if network == "BEP-20":
        addr = getattr(member, "usdt_bep20_deposit_address", None)
        idx = getattr(member, "usdt_bep20_derivation_index", None)
        if not addr or idx is None or not (str(addr).startswith("0x") and len(str(addr)) == 42):
            return {"needed": False, "address": None, "fund_amount": 0.0}
        bal = get_bnb_balance(addr)
        if bal is not None and bal >= float(GAS_FUND_BEP20_MIN_BNB):
            return {"needed": False, "address": addr, "fund_amount": 0.0}
        return {"needed": True, "address": addr, "fund_amount": float(GAS_FUND_BEP20_BNB)}
    else:
        addr = getattr(member, "usdt_deposit_address", None)
        idx = getattr(member, "usdt_derivation_index", None)
        if not addr or idx is None or not (str(addr).startswith("T") and len(str(addr)) == 34):
            return {"needed": False, "address": None, "fund_amount": 0.0}
        bal = _get_trx_balance(addr)
        if bal is not None and bal >= float(GAS_FUND_TRC20_MIN_TRX):
            return {"needed": False, "address": addr, "fund_amount": 0.0}
        return {"needed": True, "address": addr, "fund_amount": float(GAS_FUND_TRC20_TRX)}


def _charge_member_gas_fee(member, gas_fee: Decimal):
    """Deduct the gas fee from the member's crypto_wallet first, falling back to cash_wallet.
    Mutates member.crypto_wallet / member.cash_wallet. Returns the split
    {'usdt': Decimal, 'cash': Decimal} actually deducted."""
    from_usdt = Decimal("0")
    from_cash = Decimal("0")
    remaining = gas_fee
    usdt_bal = Decimal(str(getattr(member, "crypto_wallet") or 0))
    if remaining > 0 and usdt_bal > 0:
        from_usdt = min(remaining, usdt_bal)
        member.crypto_wallet = (usdt_bal - from_usdt).quantize(Decimal("0.000001"))
        remaining -= from_usdt
    if remaining > 0:
        cash_bal = Decimal(str(getattr(member, "cash_wallet") or 0))
        if cash_bal < remaining:
            raise ValueError(
                f"Insufficient balance for the ${float(gas_fee):.2f} gas fee. "
                f"Needs ${float(remaining):.2f} more in Cash Wallet."
            )
        from_cash = remaining
        member.cash_wallet = (cash_bal - from_cash).quantize(Decimal("0.000001"))
    return {"usdt": from_usdt, "cash": from_cash}


def _refund_member_gas_fee(member, split: dict):
    """Reverse a _charge_member_gas_fee split back onto the member's wallets."""
    if split.get("usdt", 0) > 0:
        member.crypto_wallet = (Decimal(str(member.crypto_wallet or 0)) + split["usdt"]).quantize(Decimal("0.000001"))
    if split.get("cash", 0) > 0:
        member.cash_wallet = (Decimal(str(member.cash_wallet or 0)) + split["cash"]).quantize(Decimal("0.000001"))


def two_step_external_withdraw(member, network: str, to_address: str, amount: Decimal, gas_fund_amount: float = 0.0) -> tuple:
    """Broadcast a 2-hop external withdrawal:
      gas   : corporate funds native TRX/BNB on the member's custodial wallet if short
      step 1: corporate wallet → member's custodial wallet (USDT)
      step 2: member's custodial wallet (from its own derivation index) → external destination
    Returns (step1_hash, step2_hash). On step-2 failure the member wallet is swept back
    to the corporate wallet so funds are never stranded."""
    if network == "BEP-20":
        member_addr = member.usdt_bep20_deposit_address
        member_idx = member.usdt_bep20_derivation_index
        withdraw_url = f"{WALLET_API_URL}/wallet/bep20/withdraw"
        fund_url = f"{WALLET_API_URL}/wallet/bep20/send-bnb"
        fund_from = CORPORATE_BEP20_WALLET_INDEX
        valid_addr = bool(member_addr) and str(member_addr).startswith("0x") and len(str(member_addr)) == 42
    else:
        member_addr = member.usdt_deposit_address
        member_idx = member.usdt_derivation_index
        withdraw_url = f"{WALLET_API_URL}/wallet/withdraw"
        fund_url = f"{WALLET_API_URL}/wallet/send-trx"
        fund_from = CORPORATE_WALLET_INDEX
        valid_addr = bool(member_addr) and str(member_addr).startswith("T") and len(str(member_addr)) == 34

    if not valid_addr or member_idx is None:
        raise ValueError(f"Member has no custodial wallet on {network}. External withdrawals require a {network} wallet.")

    if gas_fund_amount > 0:
        resp = requests.post(
            fund_url,
            json={"from_index": fund_from, "to_address": member_addr, "amount": gas_fund_amount},
            timeout=60,
        )
        if resp.status_code != 200:
            raise ValueError(f"Gas funding failed (corporate → member wallet): {resp.text[:200]}")

    resp1 = requests.post(
        withdraw_url,
        json={"from_index": CORPORATE_WALLET_INDEX, "to_address": member_addr, "amount": float(amount)},
        timeout=60,
    )
    if resp1.status_code != 200:
        raise ValueError(f"Step 1 (corporate → member wallet) failed: {resp1.text[:200]}")
    step1_hash = resp1.json().get("tx_hash", "manual")

    resp2 = requests.post(
        withdraw_url,
        json={"from_index": member_idx, "to_address": to_address, "amount": float(amount)},
        timeout=60,
    )
    if resp2.status_code != 200:
        try:
            requests.post(f"{WALLET_API_URL}/wallet/sweep", json={"from_index": member_idx}, timeout=60)
        except Exception:
            pass
        raise ValueError(f"Step 2 (member wallet → external) failed: {resp2.text[:200]}")

    step2_hash = resp2.json().get("tx_hash", "manual")
    return step1_hash, step2_hash


def sync_paid_invoices_from_gateway(db: Session, member_id: Optional[UUID] = None):
    # 1. Sync from Gateway paid invoices
    try:
        resp = requests.get(f"{WALLET_API_URL}/wallet/invoices?status=paid&limit=50", timeout=10)
        if resp.status_code == 200:
            invoices = resp.json()
            if isinstance(invoices, list):
                for inv in invoices:
                    tx_hash = inv.get("tx_hash")
                    to_address = inv.get("address")
                    if not tx_hash or not to_address:
                        continue

                    # Find the member associated with this address
                    member = db.query(models.Member).filter(
                        models.Member.usdt_deposit_address == to_address
                    ).first()
                    if not member:
                        continue

                    # If filtering by member, skip other members
                    if member_id and member.id != member_id:
                        continue

                    # Check if this tx_hash was already processed as a deposit for this member
                    existing = db.query(models.UsdtTransaction).filter(
                        models.UsdtTransaction.tx_hash == tx_hash,
                        models.UsdtTransaction.tx_type == "deposit",
                        models.UsdtTransaction.member_id == member.id
                    ).first()
                    if existing:
                        continue

                    # Skip if this tx_hash is already recorded as a corporate payout/withdrawal
                    # or external transfer (corporate-initiated sends are not member deposits)
                    corp_tx = db.query(models.UsdtTransaction).filter(
                        models.UsdtTransaction.tx_hash == tx_hash,
                        models.UsdtTransaction.tx_type.in_(["payout", "withdrawal", "external_transfer"])
                    ).first()
                    if corp_tx:
                        continue

                    # Fetch actual value transferred to this address from TronGrid to support overpayments
                    actual_amount = Decimal(str(inv.get("amount", 0)))
                    from_addr = ""
                    try:
                        grid_resp = requests.get(
                            f"https://api.trongrid.io/v1/accounts/{to_address}/transactions/trc20",
                            timeout=8
                        )
                        if grid_resp.status_code == 200:
                            grid_data = grid_resp.json()
                            for tx in grid_data.get("data", []):
                                if tx.get("transaction_id") == tx_hash:
                                    from_addr = tx.get("from", "")
                                    val_str = tx.get("value", "0")
                                    decimals = int(tx.get("token_info", {}).get("decimals", 6))
                                    actual_amount = Decimal(val_str) / (Decimal("10") ** decimals)
                                    break
                    except Exception as e:
                        print(f"Error fetching actual amount from TronGrid: {e}")

                    # Skip corporate-wallet payouts that slipped into the invoice feed
                    if from_addr == CORPORATE_WALLET_ADDRESS:
                        continue

                    # Credit the member's wallet
                    member.crypto_wallet = (Decimal(str(member.crypto_wallet or 0)) + actual_amount).quantize(Decimal("0.000001"))

                    # Log USDT transaction
                    usdt_tx = models.UsdtTransaction(
                        member_id=member.id,
                        tx_type="deposit",
                        amount=actual_amount,
                        fee=Decimal("0"),
                        status="completed",
                        tx_hash=tx_hash,
                        to_address=to_address,
                        description=f"USDT deposit (Synced): {float(actual_amount)} USDT"
                    )
                    db.add(usdt_tx)

                    # Log general transaction
                    tx = models.Transaction(
                        member_id=member.id,
                        tx_type="USDT_DEPOSIT",
                        amount=float(actual_amount),
                        description=f"USDT deposit confirmed (Synced): {float(actual_amount)} USDT (TX: {tx_hash[:16]}...)"
                    )
                    db.add(tx)

                    # Notify member
                    notification = models.Notification(
                        member_id=member.id,
                        title="USDT Deposit Received",
                        content=f"{float(actual_amount)} USDT has been deposited to your wallet. TX: {tx_hash[:16]}..."
                    )
                    db.add(notification)
                    db.commit()
    except Exception as e:
        print(f"Error during usdt gateway sync: {e}")

    # 2. Sync directly from TronGrid for all active deposit addresses
    try:
        if member_id:
            active_members = db.query(models.Member).filter(
                models.Member.id == member_id,
                models.Member.usdt_deposit_address != None
            ).all()
        else:
            active_members = db.query(models.Member).filter(
                models.Member.usdt_deposit_address != None
            ).all()

        for m in active_members:
            # Skip corporate wallet addresses (old and new mnemonic) to avoid
            # rate limit / transaction pollution
            if (m.usdt_deposit_address in (CORPORATE_WALLET_ADDRESS, _NEW_CORP_TRC20)
                    or m.usdt_derivation_index == CORPORATE_WALLET_INDEX):
                continue

            # Sleep briefly to avoid 429 errors from TronGrid when syncing multiple accounts
            if len(active_members) > 1:
                time.sleep(0.5)

            addr = m.usdt_deposit_address
            try:
                grid_resp = requests.get(
                    f"https://api.trongrid.io/v1/accounts/{addr}/transactions/trc20",
                    timeout=8
                )
                if grid_resp.status_code == 200:
                    grid_data = grid_resp.json()
                    for tx in grid_data.get("data", []):
                        tx_hash = tx.get("transaction_id")
                        to_addr = tx.get("to")
                        if not tx_hash or to_addr != addr:
                            continue

                        # Skip corporate-wallet payouts (payouts already recorded as payout transactions).
                        # Covers BOTH corporate wallets: old mnemonic (TRVZ9...) and new (TRNAu...),
                        # so 2-step withdrawal/sweep funding is never miscredited as a deposit.
                        if tx.get("from", "") in (CORPORATE_WALLET_ADDRESS, _NEW_CORP_TRC20):
                            continue

                        # Verify token is USDT
                        token_info = tx.get("token_info", {})
                        if token_info.get("symbol", "").upper() != "USDT":
                            continue

                        # Check if already processed as a deposit for this member
                        existing = db.query(models.UsdtTransaction).filter(
                            models.UsdtTransaction.tx_hash == tx_hash,
                            models.UsdtTransaction.tx_type == "deposit",
                            models.UsdtTransaction.member_id == m.id
                        ).first()
                        if existing:
                            continue

                        val_str = tx.get("value", "0")
                        decimals = int(token_info.get("decimals", 6))
                        actual_amount = Decimal(val_str) / (Decimal("10") ** decimals)

                        if actual_amount <= 0:
                            continue

                        # Credit the member's wallet
                        m.crypto_wallet = (Decimal(str(m.crypto_wallet or 0)) + actual_amount).quantize(Decimal("0.000001"))

                        # Log USDT transaction
                        usdt_tx = models.UsdtTransaction(
                            member_id=m.id,
                            tx_type="deposit",
                            amount=actual_amount,
                            fee=Decimal("0"),
                            status="completed",
                            tx_hash=tx_hash,
                            to_address=addr,
                            description=f"USDT direct deposit (On-Chain Synced): {float(actual_amount)} USDT"
                        )
                        db.add(usdt_tx)

                        # Log general transaction
                        db_tx = models.Transaction(
                            member_id=m.id,
                            tx_type="USDT_DEPOSIT",
                            amount=float(actual_amount),
                            description=f"USDT deposit confirmed (On-Chain Synced): {float(actual_amount)} USDT (TX: {tx_hash[:16]}...)"
                        )
                        db.add(db_tx)

                        # Notify member
                        notification = models.Notification(
                            member_id=m.id,
                            title="USDT Deposit Received",
                            content=f"{float(actual_amount)} USDT has been deposited directly to your wallet. TX: {tx_hash[:16]}..."
                        )
                        db.add(notification)
                        db.commit()
            except Exception as ex:
                print(f"Error syncing TronGrid direct deposits for address {addr}: {ex}")
    except Exception as e:
        print(f"Error during on-chain usdt sync: {e}")

def sync_corporate_outgoing_transfers(db: Session):
    """Record corporate-wallet USDT transfers (both outgoing and incoming) as
    external_transfer records so Admin can monitor every USDT moving in/out.
    Fetches all TRC-20 transactions for the corporate wallet in a single call.
    Throttled to once per minute to respect TronGrid rate limits."""
    import time as _time
    global _corp_sync_last_run
    now = _time.time()
    if _corp_sync_last_run and (now - _corp_sync_last_run) < 60:
        return
    _corp_sync_last_run = now
    try:
        txs = _fetch_trc20_usdt(CORPORATE_WALLET_ADDRESS)
        if not txs:
            print("sync_corporate_outgoing_transfers: no TRC-20 feed available")
            return
        existing_keys = set()
        for h, to_addr, frm_addr, amt in db.query(
            models.UsdtTransaction.tx_hash,
            models.UsdtTransaction.to_address,
            models.UsdtTransaction.from_address,
            models.UsdtTransaction.amount,
        ).filter(models.UsdtTransaction.tx_hash != None).all():
            h16 = (h or "")[:16]
            if not h16:
                continue
            try:
                amt_key = round(float(amt), 2)
            except Exception:
                amt_key = None
            existing_keys.add((h16, to_addr or "", frm_addr or "", amt_key))
        operator = db.query(models.Member).filter(
            models.Member.is_admin == True
        ).order_by(models.Member.created_at.asc()).first()
        if not operator:
            print(
                "sync_corporate_outgoing_transfers: no admin member to attribute transfers to"
            )
            return
        added_out = 0
        added_in = 0
        for tx in txs:
            token_info = tx.get("token_info", {})
            if token_info.get("symbol", "").upper() != "USDT":
                continue
            tx_hash = tx.get("transaction_id")
            to_addr = tx.get("to", "")
            from_addr = tx.get("from", "")
            if not tx_hash:
                continue
            if tx_hash in IGNORED_CORPORATE_TX_HASHES:
                continue
            val_str = tx.get("value", "0")
            decimals = int(token_info.get("decimals", 6))
            try:
                amount = Decimal(val_str) / (Decimal("10") ** decimals)
            except Exception:
                continue
            if amount < MIN_TRACKED_USDT_AMOUNT or amount > Decimal("1000000"):
                continue
            try:
                amt_key = round(float(amount), 2)
            except Exception:
                amt_key = None
            is_outgoing = (
                from_addr == CORPORATE_WALLET_ADDRESS
                and to_addr != CORPORATE_WALLET_ADDRESS
            )
            is_incoming = (
                to_addr == CORPORATE_WALLET_ADDRESS
                and from_addr != CORPORATE_WALLET_ADDRESS
            )
            if not is_outgoing and not is_incoming:
                continue
            if (tx_hash[:16], to_addr, from_addr, amt_key) in existing_keys:
                continue
            if is_outgoing:
                desc = f"[EXTERNAL TRANSFER] Corporate wallet USDT sent to {to_addr}"
            else:
                desc = f"[CORPORATE INCOMING] {float(amount):.2f} USDT received from {from_addr}"

            db.add(
                models.UsdtTransaction(
                    member_id=operator.id,
                    tx_type="external_transfer",
                    amount=amount,
                    fee=Decimal("0"),
                    status="completed",
                    tx_hash=tx_hash,
                    to_address=to_addr,
                    from_address=from_addr,
                    description=desc,
                )
            )
            if is_outgoing:
                added_out += 1
            else:
                added_in += 1
        if added_out or added_in:
            db.commit()
            print(
                f"sync_corporate_outgoing_transfers: recorded {added_out} outgoing + {added_in} incoming TRC-20 corporate transfer(s)"
            )
    except Exception as e:
        print(f"Error syncing corporate outgoing transfers: {e}")

# ── Wallet issuance external-payment matching ($110 to corporate wallet) ──
_issuance_sync_last_run = None
CORPORATE_WALLET_ISSUANCE_FEE = Decimal("110.00")   # amount member must send to corporate wallet

def sync_wallet_issuance_deposits(db: Session):
    """Match incoming USDT transfers to the corporate wallet against pending wallet
    issuance requests. A member who cannot cover the $110 wallet cost from cash
    sends the SHORTFALL in USDT from their registered external wallet to the
    corporate wallet; the scan matches on the external source address (sender-
    address matching — USDT transfers carry no memo field), marks the request
    DEPOSIT_RECEIVED and records the deposit in the admin USDT activity feed.
    Throttled to once per minute."""
    import time as _time
    global _issuance_sync_last_run
    now = _time.time()
    if _issuance_sync_last_run and (now - _issuance_sync_last_run) < 60:
        return
    _issuance_sync_last_run = now
    try:
        pending = db.query(models.WalletIssuanceRequest).filter(
            models.WalletIssuanceRequest.status.in_(["PENDING_DEPOSIT", "DEPOSIT_RECEIVED"])
        ).all()
        if not pending:
            return
        txs = _fetch_trc20_usdt(CORPORATE_TRC20_RECEIVE_ADDRESS)
        if not txs:
            print("sync_wallet_issuance_deposits: no TRC-20 feed available")
            return
        used_hashes = set()
        for h in db.query(models.UsdtTransaction.tx_hash).filter(models.UsdtTransaction.tx_hash != None).all():
            h16 = (h[0] or "")[:16]
            if h16:
                used_hashes.add(h16)
        matched = 0
        for tx in txs:
            token_info = tx.get("token_info", {})
            if token_info.get("symbol", "").upper() != "USDT":
                continue
            tx_hash = tx.get("transaction_id")
            to_addr = tx.get("to", "")
            from_addr = tx.get("from", "")
            if not tx_hash or to_addr != CORPORATE_TRC20_RECEIVE_ADDRESS or from_addr == CORPORATE_TRC20_RECEIVE_ADDRESS:
                continue
            if tx_hash[:16] in used_hashes:
                continue
            val_str = tx.get("value", "0")
            decimals = int(token_info.get("decimals", 6))
            try:
                amount = Decimal(val_str) / (Decimal("10") ** decimals)
            except Exception:
                continue
            for req in pending:
                if req.status == "COMPLETED" or not req.external_from_address:
                    continue
                # Expected deposit = shortfall (cash covers the rest of the $110).
                expected = Decimal(str(req.expected_amount or WALLET_ISSUANCE_TOTAL))
                if amount < expected:
                    continue
                if req.external_from_address == from_addr:
                    req.deposit_tx_hash = tx_hash
                    req.status = "DEPOSIT_RECEIVED"
                    db.add(models.UsdtTransaction(
                        member_id=req.member_id,
                        tx_type="wallet_issuance_fee",
                        amount=amount,
                        fee=Decimal("0"),
                        status="completed",
                        tx_hash=tx_hash,
                        to_address=CORPORATE_TRC20_RECEIVE_ADDRESS,
                        from_address=from_addr,
                        description=f"[WALLET ISSUANCE] {float(amount):.2f} USDT (shortfall) received from external wallet for wallet issuance. $50 wallet credit + $50 gas + $10 setup fee."
                    ))
                    db.add(models.Transaction(
                        member_id=req.member_id,
                        tx_type="USDT_DEPOSIT",
                        amount=float(amount),
                        description=f"USDT wallet issuance shortfall payment received from external wallet ({from_addr}). TX: {tx_hash[:16]}..."
                    ))
                    db.add(models.Notification(
                        member_id=req.member_id,
                        title="USDT Wallet Issuance Payment Received",
                        content=f"Your {float(amount):.2f} USDT payment for wallet issuance was received. Admin will verify and issue your wallet shortly."
                    ))
                    matched += 1
                    break
        if matched:
            db.commit()
            print(f"sync_wallet_issuance_deposits: matched {matched} wallet issuance deposit(s)")
    except Exception as e:
        print(f"Error syncing wallet issuance deposits: {e}")


# ── Auto-issue from Cash Wallet when the member never sent the external $110 ──
_auto_issuance_last_run = None


def auto_complete_pending_wallet_issuances(db: Session):
    """When a member could not (or did not) send the $110 external deposit but her
    Cash Wallet has since grown to cover the full wallet setup fee, automatically
    deduct the setup fee from Cash and issue her new personal USDT wallet
    (TRC-20 or BEP-20). Only targets requests still waiting for the external
    deposit (no deposit_tx_hash recorded) so an externally-funded issuance is
    never double-charged. Throttled to once per 2 minutes."""
    import time as _t
    global _auto_issuance_last_run
    now = _t.time()
    if _auto_issuance_last_run and (now - _auto_issuance_last_run) < 120:
        return
    _auto_issuance_last_run = now
    try:
        pending = db.query(models.WalletIssuanceRequest).filter(
            models.WalletIssuanceRequest.status == "PENDING_DEPOSIT",
            models.WalletIssuanceRequest.deposit_tx_hash.is_(None)
        ).all()
    except Exception as e:
        print(f"auto_complete_pending_wallet_issuances: query error: {e}")
        return
    for req in pending:
        try:
            _auto_issue_wallet_from_cash(db, req)
        except Exception as e:
            print(f"auto_complete_pending_wallet_issuances: failed for request {req.id}: {e}")
            db.rollback()


def _auto_issue_wallet_from_cash(db: Session, req):
    """Complete a pending issuance request from the member's Cash Wallet when it
    has grown to cover the full $110 wallet cost (cash-first rule): deduct $110,
    credit +$50 to the internal USDT ledger, fund $50 gas on-chain, keep $10
    house fee, and issue the fresh wallet. Only runs for requests still awaiting
    the external deposit (no deposit_tx_hash) so an externally-funded issuance
    is never double-charged. Returns True if issued, False if not yet eligible."""
    member = req.member
    if not member:
        return False
    network = req.network or "TRC-20"
    required = WALLET_ISSUANCE_TOTAL
    cash = Decimal(str(member.cash_wallet or 0))
    if cash < required:
        return False
    invoice_id = f"member-{member.id}-bep20" if network == "BEP-20" else f"member-{member.id}"
    try:
        result = get_or_create_wallet(invoice_id, network=network)
    except Exception as e:
        print(f"_auto_issue_wallet_from_cash: wallet generation failed for {member.email}: {e}")
        return False

    member.cash_wallet = (cash - required).quantize(Decimal("0.000001"))
    member.crypto_wallet = (Decimal(str(member.crypto_wallet or 0)) + WALLET_ISSUANCE_USDT_CREDIT).quantize(Decimal("0.000001"))
    if network == "BEP-20":
        member.usdt_bep20_deposit_address = result["address"]
        member.usdt_bep20_wallet_address = result["address"]
        member.usdt_bep20_wallet_status = "APPROVED"
        member.usdt_bep20_derivation_index = result.get("derivation_index")
    else:
        member.usdt_deposit_address = result["address"]
        member.usdt_wallet_address = result["address"]
        member.usdt_wallet_status = "APPROVED"
        member.usdt_derivation_index = result.get("derivation_index")
    member.usdt_wallet_network = network

    req.issued_address = result["address"]
    req.status = "COMPLETED"

    fee_amt = WALLET_ISSUANCE_HOUSE_FEE
    gas_amt = WALLET_ISSUANCE_GAS_USD
    credit_amt = WALLET_ISSUANCE_USDT_CREDIT
    db.add(models.Transaction(
        member_id=member.id,
        tx_type="WALLET_ISSUANCE",
        amount=-float(required),
        currency="USD",
        description=f"USDT ({network}) wallet auto-issued from Cash Wallet: ${float(required):.2f} = ${float(fee_amt):.2f} fee + ${float(gas_amt):.2f} gas + ${float(credit_amt):.2f} USDT ledger credit. Address: {result['address']}"
    ))
    db.add(models.Notification(
        member_id=member.id,
        title="USDT Wallet Issued (Paid from Cash Wallet)",
        content=f"Your USDT ({network}) wallet has been issued automatically. ${float(required):.2f} was deducted from your Cash Wallet; ${float(credit_amt):.2f} USDT credited to your wallet and ${float(gas_amt):.0f} in {('BNB' if network == 'BEP-20' else 'TRX')} gas funded on-chain. Deposit address: {result['address']}"
    ))
    db.add(models.AdminLog(
        admin_id=member.id,
        target_type="MEMBER",
        target_id=str(member.id),
        action="AUTO_ISSUE_USDT_WALLET",
        new_value=f"USDT ({network}) wallet auto-issued from Cash Wallet (${float(required):.2f} deducted, +${float(credit_amt):.2f} USDT ledger, ${float(gas_amt):.2f} gas, ${float(fee_amt):.2f} fee): {result['address']}"
    ))
    db.commit()

    try:
        allocate_issuance_gas(member, db, network=network)
    except Exception as e:
        print(f"_auto_issue_wallet_from_cash: gas funding failed for {member.email}: {e}")

    print(f"_auto_issue_wallet_from_cash: issued {network} wallet for {member.email} (${float(required):.2f} from Cash)")
    return True


# ── BEP-20 (BSC) helpers & sync ──

def _bsc_rpc(method: str, params: list) -> dict:
    """Call a BSC JSON-RPC method, rotating across public nodes on failure.
    403/429 (IP blocks/rate limits) and JSON-RPC errors trigger the next endpoint."""
    last_err = None
    for url in BSC_RPC_URLS:
        try:
            resp = requests.post(
                url,
                json={"jsonrpc": "2.0", "method": method, "params": params, "id": 1},
                headers={"Content-Type": "application/json"},
                timeout=15,
            )
            if resp.status_code in (401, 403, 429):
                last_err = f"HTTP {resp.status_code} from {url}"
                continue
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                last_err = ValueError(f"BSC RPC {method} error @ {url}: {data['error']}")
                continue
            return data
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"All BSC RPC endpoints failed for {method}: {last_err}")


def get_bep20_usdt_balance(address: str):
    """Return on-chain BEP-20 USDT balance (Decimal) for a 0x address, or None on error."""
    if not address or not address.startswith("0x") or len(address) != 42:
        return None
    try:
        selector = "0x70a08231"  # balanceOf(address)
        padded = address.lower().replace("0x", "").rjust(64, "0")
        res = _bsc_rpc("eth_call", [{"to": BEP20_USDT_CONTRACT, "data": selector + padded}, "latest"])
        return Decimal(int(res["result"], 16)) / (Decimal("10") ** BEP20_USDT_DECIMALS)
    except Exception as e:
        print(f"[BSC] balanceOf failed for {address}: {e}")
        return None


def get_bnb_balance(address: str):
    """Return on-chain BNB balance (float) for a 0x address, or None on error."""
    if not address or not address.startswith("0x") or len(address) != 42:
        return None
    try:
        res = _bsc_rpc("eth_getBalance", [address, "latest"])
        return int(res["result"], 16) / 1e18
    except Exception as e:
        print(f"[BSC] getBalance failed for {address}: {e}")
        return None


def allocate_bep20_bnb(member, db):
    """Deduct the $50 BNB setup fee from the member's cash wallet and send BNB
    (valued at $45 at the live BNB/USD price) to the member's BEP-20 wallet so
    they can pay BSC gas to transact USDT. $5 (10%) is the processing fee.

    Requires the member to have a BEP-20 deposit address and at least $50 in
    cash. Returns a dict describing the result. Raises HTTPException if the
    member is not eligible or prerequisites are not met.
    """
    if not member.usdt_bep20_deposit_address:
        raise HTTPException(status_code=400, detail="BEP-20 wallet is not issued yet.")
    cash = Decimal(str(member.cash_wallet or 0))
    if cash < BNB_SETUP_FEE:
        raise HTTPException(
            status_code=400,
            detail=f"Cash wallet balance (${float(cash):.2f}) is below the ${float(BNB_SETUP_FEE):.0f} BNB setup fee."
        )

    price = get_bnb_price_usdt()
    bnb_amount = (BNB_SETUP_BNB_USD_AMOUNT / Decimal(str(price))).quantize(Decimal("0.00000001"))

    try:
        resp = requests.post(
            f"{WALLET_API_URL}/wallet/bep20/send-bnb",
            json={
                "from_index": CORPORATE_BEP20_WALLET_INDEX,
                "to_address": member.usdt_bep20_deposit_address,
                "amount": float(bnb_amount),
            },
            timeout=60
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to reach gateway to send BNB: {e}")
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"BNB transfer failed on gateway: {resp.text[:200]}")

    processing_fee = (BNB_SETUP_FEE * BNB_SETUP_PROCESSING_PCT).quantize(Decimal("0.01"))
    member.cash_wallet = (cash - BNB_SETUP_FEE).quantize(Decimal("0.000001"))
    db.add(models.Transaction(
        member_id=member.id,
        tx_type="BNB_SETUP",
        amount=-float(BNB_SETUP_FEE),
        currency="USD",
        description=f"BEP-20 BNB setup: ${float(BNB_SETUP_FEE):.2f} deducted from cash wallet (${float(processing_fee):.2f} processing fee + ${float(BNB_SETUP_BNB_USD_AMOUNT):.2f} BNB). {float(bnb_amount):.6f} BNB @ ${price:.2f} sent to {member.usdt_bep20_deposit_address}"
    ))
    db.add(models.Notification(
        member_id=member.id,
        title="BEP-20 BNB Gas Funded",
        content=f"Your BEP-20 wallet has been funded with {float(bnb_amount):.6f} BNB (≈${float(BNB_SETUP_BNB_USD_AMOUNT):.0f}.00) for network gas fees. ${float(BNB_SETUP_FEE):.2f} was deducted from your Cash Wallet (${float(processing_fee):.2f} processing fee)."
    ))
    db.add(models.AdminLog(
        admin_id=member.id,
        target_type="MEMBER",
        target_id=str(member.id),
        action="BNB_SETUP",
        new_value=f"BEP-20 BNB gas setup: ${float(BNB_SETUP_FEE):.2f} charged (${float(processing_fee):.2f} processing fee, ${float(BNB_SETUP_BNB_USD_AMOUNT):.2f} BNB). {float(bnb_amount):.6f} BNB @ ${price:.2f} -> {member.usdt_bep20_deposit_address}"
    ))
    db.commit()

    return {
        "success": True,
        "fee_charged": float(BNB_SETUP_FEE),
        "processing_fee": float(processing_fee),
        "bnb_usd_value": float(BNB_SETUP_BNB_USD_AMOUNT),
        "bnb_price": price,
        "bnb_amount": float(bnb_amount),
        "address": member.usdt_bep20_deposit_address,
    }


def allocate_issuance_gas(member, db, network: str = "TRC-20", gas_usd: Decimal = None):
    """Fund native gas on the member's fresh custodial wallet at issuance time.

    Covered by the wallet-issuance economics, so it NEVER charges the member's
    cash wallet: for new members the gas is part of the $110 they paid; for free
    re-issues (incident remediation) the company absorbs the $50. TRC-20 wallets
    receive TRX, BEP-20 wallets receive BNB, each worth `gas_usd` (~$50) at the
    live price. Raises HTTPException on prerequisite/broadcast failure so the
    caller can surface the warning without blocking the wallet issuance.
    """
    gas_usd = gas_usd or WALLET_ISSUANCE_GAS_USD
    if network == "BEP-20":
        if not member.usdt_bep20_deposit_address:
            raise HTTPException(status_code=400, detail="BEP-20 wallet is not issued yet.")
        price = Decimal(str(get_bnb_price_usdt()))
        amount = (gas_usd / price).quantize(Decimal("0.00000001"))
        url = f"{WALLET_API_URL}/wallet/bep20/send-bnb"
        from_index = CORPORATE_BEP20_WALLET_INDEX
        to_address = member.usdt_bep20_deposit_address
        symbol = "BNB"
    elif network == "TRC-20":
        if not member.usdt_deposit_address:
            raise HTTPException(status_code=400, detail="TRC-20 wallet is not issued yet.")
        price = Decimal(str(get_trx_price_usdt()))
        amount = (gas_usd / price).quantize(Decimal("0.000001"))
        url = f"{WALLET_API_URL}/wallet/send-trx"
        from_index = CORPORATE_WALLET_INDEX
        to_address = member.usdt_deposit_address
        symbol = "TRX"
    else:
        raise HTTPException(status_code=400, detail="Invalid network. Choose 'TRC-20' or 'BEP-20'.")

    try:
        resp = requests.post(
            url,
            json={"from_index": from_index, "to_address": to_address, "amount": float(amount)},
            timeout=60,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to reach gateway to fund {symbol}: {e}")
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"{symbol} gas funding failed on gateway: {resp.text[:200]}")

    db.add(models.AdminLog(
        admin_id=member.id,
        target_type="MEMBER",
        target_id=str(member.id),
        action="ISSUANCE_GAS_FUND",
        new_value=f"{network} issuance gas funded free: {float(amount):.6f} {symbol} (≈${float(gas_usd):.2f} @ ${float(price):.2f}) -> {to_address}"
    ))
    db.add(models.Notification(
        member_id=member.id,
        title=f"{network} Wallet Gas Funded",
        content=f"Your {network} wallet has been funded with {float(amount):.6f} {symbol} (≈${float(gas_usd):.0f}) for network gas fees so you can transact USDT."
    ))
    db.commit()

    return {
        "success": True,
        "network": network,
        "symbol": symbol,
        "gas_usd_value": float(gas_usd),
        "price": float(price),
        "amount": float(amount),
        "address": to_address,
    }


def _fetch_bep20_transfers_to(address: str, from_block_hex: str = None) -> list:
    """Fetch BEP-20 USDT Transfer logs where the recipient == address.
    Returns list of {tx_hash, from, to, amount(Decimal), block}."""
    to_padded = "0x" + address.lower().replace("0x", "").rjust(64, "0")
    transfer_topic = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    if from_block_hex is None:
        try:
            block = int(_bsc_rpc("eth_blockNumber", [])["result"], 16)
            from_block_hex = hex(max(0, block - 5000))
        except Exception:
            from_block_hex = "0x1"
    params = [{
        "fromBlock": from_block_hex,
        "toBlock": "latest",
        "address": BEP20_USDT_CONTRACT,
        "topics": [transfer_topic, None, to_padded],
    }]
    res = _bsc_rpc("eth_getLogs", params)
    logs = res.get("result") or []
    out = []
    for log in logs:
        topics = log.get("topics", [])
        if len(topics) < 3:
            continue
        from_addr = "0x" + topics[1][-40:]
        amount_units = int(log.get("data", "0x0"), 16)
        out.append({
            "tx_hash": log.get("transactionHash", ""),
            "from": from_addr,
            "to": address,
            "amount": Decimal(amount_units) / (Decimal("10") ** BEP20_USDT_DECIMALS),
            "block": int(log.get("blockNumber", "0x0"), 16),
        })
    return out


# ── BEP-20 wallet issuance external-payment matching ($110 to corporate BEP-20 wallet) ──
_bep20_issuance_sync_last_run = None
_bep20_issuance_from_block = None


def sync_bep20_issuance_deposits(db: Session):
    """Match incoming BEP-20 USDT transfers to the corporate BEP-20 wallet against
    pending BEP-20 wallet issuance requests, mirroring the TRC-20 flow. Throttled."""
    import time as _time
    global _bep20_issuance_sync_last_run, _bep20_issuance_from_block
    now = _time.time()
    if _bep20_issuance_sync_last_run and (now - _bep20_issuance_sync_last_run) < 60:
        return
    _bep20_issuance_sync_last_run = now
    try:
        pending = db.query(models.WalletIssuanceRequest).filter(
            models.WalletIssuanceRequest.status.in_(["PENDING_DEPOSIT", "DEPOSIT_RECEIVED"]),
            models.WalletIssuanceRequest.network == "BEP-20"
        ).all()
        if not pending:
            return

        # Scan a rolling window (last ~5,000 blocks ≈ 4h at 3s/block) to be resilient
        from_block = _bep20_issuance_from_block
        if from_block is None:
            try:
                block = int(_bsc_rpc("eth_blockNumber", [])["result"], 16)
                from_block = hex(max(0, block - 5000))
            except Exception:
                from_block = "0x1"
        transfers = _fetch_bep20_transfers_to(CORPORATE_BEP20_RECEIVE_ADDRESS, from_block)

        used_hashes = set()
        for h in db.query(models.UsdtTransaction.tx_hash).filter(models.UsdtTransaction.tx_hash != None).all():
            h16 = (h[0] or "")[:16]
            if h16:
                used_hashes.add(h16)

        matched = 0
        for tx in transfers:
            tx_hash = tx["tx_hash"]
            from_addr = tx["from"]
            amount = tx["amount"]
            if not tx_hash or tx_hash[:16] in used_hashes:
                continue
            if from_addr.lower() == CORPORATE_BEP20_RECEIVE_ADDRESS.lower():
                continue
            for req in pending:
                if req.status == "COMPLETED" or not req.external_from_address:
                    continue
                # Expected deposit = shortfall (cash covers the rest of the $110).
                expected = Decimal(str(req.expected_amount or WALLET_ISSUANCE_TOTAL))
                if amount < expected:
                    continue
                if req.external_from_address.lower() == from_addr.lower():
                    req.deposit_tx_hash = tx_hash
                    req.status = "DEPOSIT_RECEIVED"
                    db.add(models.UsdtTransaction(
                        member_id=req.member_id,
                        tx_type="wallet_issuance_fee",
                        amount=amount,
                        fee=Decimal("0"),
                        status="completed",
                        tx_hash=tx_hash,
                        to_address=CORPORATE_BEP20_RECEIVE_ADDRESS,
                        from_address=from_addr,
                        description=f"[WALLET ISSUANCE BEP-20] {float(amount):.2f} USDT (shortfall) received from external wallet for wallet issuance. $50 wallet credit + $50 gas + $10 setup fee."
                    ))
                    db.add(models.Transaction(
                        member_id=req.member_id,
                        tx_type="USDT_DEPOSIT",
                        amount=float(amount),
                        description=f"USDT (BEP-20) wallet issuance payment received from external wallet ({from_addr}). TX: {tx_hash[:16]}..."
                    ))
                    db.add(models.Notification(
                        member_id=req.member_id,
                        title="USDT Wallet Issuance Payment Received (BEP-20)",
                        content=f"Your {float(amount):.2f} USDT (BEP-20) payment for wallet issuance was received. Admin will verify and issue your wallet shortly."
                    ))
                    matched += 1
                    break
        if matched:
            db.commit()
            print(f"sync_bep20_issuance_deposits: matched {matched} BEP-20 wallet issuance deposit(s)")
    except Exception as e:
        print(f"Error syncing BEP-20 wallet issuance deposits: {e}")


# ── BEP-20 member direct deposit sync (BEP-20 wallet receives USDT) ──
_bep20_member_sync_last_run = None


def sync_bep20_member_deposits(db: Session):
    """Credit member crypto_wallet for direct BEP-20 USDT deposits into their
    BEP-20 wallet addresses. Mirrors the TRC-20 direct TronGrid sync."""
    global _bep20_member_sync_last_run
    import time as _time
    now = _time.time()
    if _bep20_member_sync_last_run and (now - _bep20_member_sync_last_run) < 120:
        return
    _bep20_member_sync_last_run = now
    try:
        members = db.query(models.Member).filter(
            models.Member.usdt_bep20_deposit_address != None
        ).all()
        for m in members:
            addr = m.usdt_bep20_deposit_address
            if not addr or addr == CORPORATE_BEP20_WALLET_ADDRESS:
                continue
            try:
                transfers = _fetch_bep20_transfers_to(addr)
            except Exception as ex:
                print(f"[BSC] direct deposit sync error for {addr}: {ex}")
                continue
            for tx in transfers:
                tx_hash = tx["tx_hash"]
                from_addr = tx["from"]
                amount = tx["amount"]
                if not tx_hash or amount < MIN_TRACKED_USDT_AMOUNT:
                    continue
                # Money in transit from either corporate wallet (old or new
                # mnemonic) is NEVER a member deposit — it is 2-step withdrawal
                # step 1, sweep funding, or issuance. Skip unconditionally.
                if from_addr.lower() in (
                    CORPORATE_BEP20_WALLET_ADDRESS.lower(),
                    _NEW_CORP_BEP20.lower(),
                ):
                    continue
                existing = db.query(models.UsdtTransaction).filter(
                    models.UsdtTransaction.tx_hash == tx_hash,
                    models.UsdtTransaction.tx_type == "deposit",
                    models.UsdtTransaction.member_id == m.id
                ).first()
                if existing:
                    continue
                corp_tx = db.query(models.UsdtTransaction).filter(
                    models.UsdtTransaction.tx_hash == tx_hash,
                    models.UsdtTransaction.tx_type.in_(["payout", "withdrawal", "external_transfer"])
                ).first()
                if corp_tx:
                    continue
                m.crypto_wallet = (Decimal(str(m.crypto_wallet or 0)) + amount).quantize(Decimal("0.000001"))
                db.add(models.UsdtTransaction(
                    member_id=m.id,
                    tx_type="deposit",
                    amount=amount,
                    fee=Decimal("0"),
                    status="completed",
                    tx_hash=tx_hash,
                    to_address=addr,
                    from_address=from_addr,
                    description=f"USDT (BEP-20) direct deposit: {float(amount)} USDT"
                ))
                db.add(models.Transaction(
                    member_id=m.id,
                    tx_type="USDT_DEPOSIT",
                    amount=float(amount),
                    description=f"USDT (BEP-20) deposit confirmed: {float(amount)} USDT (TX: {tx_hash[:16]}...)"
                ))
                db.add(models.Notification(
                    member_id=m.id,
                    title="USDT Deposit Received (BEP-20)",
                    content=f"{float(amount)} USDT (BEP-20) has been deposited to your wallet. TX: {tx_hash[:16]}..."
                ))
                db.commit()
    except Exception as e:
        print(f"Error syncing BEP-20 member deposits: {e}")


# ── BEP-20 corporate outgoing transfers (admin monitoring) ──
_bep20_corp_sync_last_run = None


def sync_bep20_corporate_outgoing(db: Session):
    """Record BEP-20 USDT transfers leaving the corporate BEP-20 wallet as
    external_transfer records so Admin can monitor every USDT outflow."""
    global _bep20_corp_sync_last_run
    import time as _time
    now = _time.time()
    if _bep20_corp_sync_last_run and (now - _bep20_corp_sync_last_run) < 60:
        return
    _bep20_corp_sync_last_run = now
    try:
        transfers = _fetch_bep20_transfers_from(CORPORATE_BEP20_WALLET_ADDRESS)
        if not transfers:
            return
        existing_keys = set()
        for h, to_addr, amt in db.query(
            models.UsdtTransaction.tx_hash,
            models.UsdtTransaction.to_address,
            models.UsdtTransaction.amount,
        ).filter(models.UsdtTransaction.tx_hash != None).all():
            h16 = (h or "")[:16]
            if not h16:
                continue
            try:
                amt_key = round(float(amt), 2)
            except Exception:
                amt_key = None
            existing_keys.add((h16, to_addr or "", amt_key))
        operator = db.query(models.Member).filter(
            models.Member.is_admin == True
        ).order_by(models.Member.created_at.asc()).first()
        if not operator:
            return
        added = 0
        for tx in transfers:
            tx_hash = tx["tx_hash"]
            to_addr = tx["to"]
            amount = tx["amount"]
            if not tx_hash or to_addr.lower() == CORPORATE_BEP20_WALLET_ADDRESS.lower():
                continue
            if amount < MIN_TRACKED_USDT_AMOUNT or amount > Decimal("1000000"):
                continue
            try:
                amt_key = round(float(amount), 2)
            except Exception:
                amt_key = None
            if (tx_hash[:16], to_addr, amt_key) in existing_keys:
                continue
            db.add(models.UsdtTransaction(
                member_id=operator.id,
                tx_type="external_transfer",
                amount=amount,
                fee=Decimal("0"),
                status="completed",
                tx_hash=tx_hash,
                to_address=to_addr,
                from_address=CORPORATE_BEP20_WALLET_ADDRESS,
                description=f"[EXTERNAL TRANSFER BEP-20] Corporate wallet USDT sent to {to_addr}"
            ))
            added += 1
        if added:
            db.commit()
            print(f"sync_bep20_corporate_outgoing: recorded {added} BEP-20 external transfer(s)")
    except Exception as e:
        print(f"Error syncing BEP-20 corporate outgoing transfers: {e}")


# ── BEP-20 corporate wallet incoming deposits (admin monitoring) ──
_bep20_corp_in_sync_last_run = None


def sync_bep20_corporate_incoming(db: Session):
    """Record BEP-20 USDT transfers arriving INTO the corporate BEP-20 wallet as
    external_transfer records so Admin can monitor every USDT inflow, mirroring the
    TRC-20 monitoring feed. Throttled to once per minute."""
    global _bep20_corp_in_sync_last_run
    import time as _time
    now = _time.time()
    if _bep20_corp_in_sync_last_run and (now - _bep20_corp_in_sync_last_run) < 60:
        return
    _bep20_corp_in_sync_last_run = now
    try:
        # Scan a bounded rolling window (last ~5,000 blocks ≈ 4h at 3s/block)
        from_block = None
        try:
            block = int(_bsc_rpc("eth_blockNumber", [])["result"], 16)
            from_block = hex(max(0, block - 5000))
        except Exception:
            from_block = "0x1"
        transfers = _fetch_bep20_transfers_to(CORPORATE_BEP20_WALLET_ADDRESS, from_block)
        if not transfers:
            return
        existing_keys = set()
        for h, to_addr, amt in db.query(
            models.UsdtTransaction.tx_hash,
            models.UsdtTransaction.to_address,
            models.UsdtTransaction.amount,
        ).filter(models.UsdtTransaction.tx_hash != None).all():
            h16 = (h or "")[:16]
            if not h16:
                continue
            try:
                amt_key = round(float(amt), 2)
            except Exception:
                amt_key = None
            existing_keys.add((h16, to_addr or "", amt_key))
        operator = db.query(models.Member).filter(
            models.Member.is_admin == True
        ).order_by(models.Member.created_at.asc()).first()
        if not operator:
            return
        added = 0
        for tx in transfers:
            tx_hash = tx["tx_hash"]
            from_addr = tx["from"]
            amount = tx["amount"]
            if not tx_hash or from_addr.lower() == CORPORATE_BEP20_WALLET_ADDRESS.lower():
                continue
            if amount < MIN_TRACKED_USDT_AMOUNT or amount > Decimal("1000000"):
                continue
            try:
                amt_key = round(float(amount), 2)
            except Exception:
                amt_key = None
            if (tx_hash[:16], CORPORATE_BEP20_WALLET_ADDRESS, amt_key) in existing_keys:
                continue
            db.add(models.UsdtTransaction(
                member_id=operator.id,
                tx_type="external_transfer",
                amount=amount,
                fee=Decimal("0"),
                status="completed",
                tx_hash=tx_hash,
                to_address=CORPORATE_BEP20_WALLET_ADDRESS,
                from_address=from_addr,
                description=f"[CORPORATE INCOMING BEP-20] Corporate wallet USDT received {float(amount):.2f} from {from_addr}"
            ))
            added += 1
        if added:
            db.commit()
            print(f"sync_bep20_corporate_incoming: recorded {added} BEP-20 corporate incoming transfer(s)")
    except Exception as e:
        print(f"Error syncing BEP-20 corporate incoming transfers: {e}")


# ── Native corporate-wallet coin transfers (TRX / BNB) ──
# USDT (TRC-20/BEP-20) corporate inflows/outflows were already recorded; native
# TRX and BNB funding (gas refuels, external seeding, swap gas) were NOT, which
# left the accounting feed incomplete. These syncs add them as tagged
# external_transfer rows so Admin sees all corporate cash flow, not just USDT.
_trx_native_corp_sync_last_run = None
_bnb_native_corp_sync_last_run = None
_bnb_scan_cursor = None
_bnb_scan_cursor_lock = threading.Lock()


def sync_corporate_trx_native(db: Session):
    """Record native TRX transfers (in and out) on the corporate TRON wallet as
    external_transfer rows, using the keyless Tronscan indexer (TronGrid is
    IP-blocked for this server). Throttled to once per minute."""
    import time as _time
    global _trx_native_corp_sync_last_run
    now = _time.time()
    if _trx_native_corp_sync_last_run and (now - _trx_native_corp_sync_last_run) < 60:
        return
    _trx_native_corp_sync_last_run = now
    try:
        resp = requests.get(
            f"{TRONSCAN_API}/api/transfer",
            params={
                "address": CORPORATE_WALLET_ADDRESS,
                "limit": "50",
                "start": "0",
                "sort": "-timestamp",
            },
            headers=_trongrid_headers(),
            timeout=15,
        )
        if resp.status_code != 200:
            print(f"sync_corporate_trx_native: Tronscan HTTP {resp.status_code}")
            return
        record_list = resp.json().get("data") or []
        existing_keys = set()
        for h, to_addr, frm_addr, amt in db.query(
            models.UsdtTransaction.tx_hash,
            models.UsdtTransaction.to_address,
            models.UsdtTransaction.from_address,
            models.UsdtTransaction.amount,
        ).filter(models.UsdtTransaction.tx_hash != None).all():
            h16 = (h or "")[:16]
            if not h16:
                continue
            try:
                amt_key = round(float(amt), 6)
            except Exception:
                amt_key = None
            existing_keys.add((h16, (to_addr or "").lower(), (frm_addr or "").lower(), amt_key))
        operator = db.query(models.Member).filter(
            models.Member.is_admin == True
        ).order_by(models.Member.created_at.asc()).first()
        if not operator:
            print("sync_corporate_trx_native: no admin member to attribute transfers to")
            return
        added_in = added_out = 0
        corp_l = CORPORATE_WALLET_ADDRESS.lower()
        for t in record_list:
            if not t.get("confirmed", True) or t.get("contractRet", "SUCCESS") != "SUCCESS":
                continue
            tx_hash = t.get("transactionHash") or t.get("transaction_id")
            from_addr = t.get("transferFromAddress") or ""
            to_addr = t.get("transferToAddress") or ""
            if not tx_hash:
                continue
            if tx_hash in IGNORED_CORPORATE_TX_HASHES:
                continue
            try:
                amount = Decimal(str(t.get("amount", "0"))) / Decimal("1000000")
            except Exception:
                continue
            if amount < MIN_NATIVE_TRX_AMOUNT:
                continue
            from_l, to_l = from_addr.lower(), to_addr.lower()
            is_out = from_l == corp_l and to_l != corp_l
            is_in = to_l == corp_l and from_l != corp_l
            if not is_out and not is_in:
                continue
            try:
                amt_key = round(float(amount), 6)
            except Exception:
                amt_key = None
            if (tx_hash[:16], to_l, from_l, amt_key) in existing_keys:
                continue
            if is_out:
                desc = f"[EXTERNAL TRANSFER TRX] Corporate wallet TRX sent to {to_addr}"
                added_out += 1
            else:
                desc = f"[CORPORATE INCOMING TRX] {float(amount):.4f} TRX received from {from_addr}"
                added_in += 1
            db.add(models.UsdtTransaction(
                member_id=operator.id,
                tx_type="external_transfer",
                amount=amount,
                fee=Decimal("0"),
                status="completed",
                tx_hash=tx_hash,
                to_address=to_addr,
                from_address=from_addr,
                description=desc,
            ))
        if added_in or added_out:
            db.commit()
            print(f"sync_corporate_trx_native: recorded {added_in} incoming + {added_out} outgoing native TRX transfer(s)")
    except Exception as e:
        print(f"Error syncing native TRX corporate transfers: {e}")


def _bnb_cursor_blocks():
    global _bnb_scan_cursor
    if _bnb_scan_cursor is not None:
        return _bnb_scan_cursor
    try:
        with open(_BNB_SCAN_CURSOR_FILE) as f:
            _bnb_scan_cursor = int(json.load(f).get("block", 0))
    except Exception:
        _bnb_scan_cursor = None
    return _bnb_scan_cursor


def _bnb_save_cursor(block: int):
    global _bnb_scan_cursor
    with _bnb_scan_cursor_lock:
        _bnb_scan_cursor = block
        try:
            with open(_BNB_SCAN_CURSOR_FILE, "w") as f:
                json.dump({"block": block}, f)
        except Exception as e:
            print(f"sync_corporate_bnb_native: cursor save error: {e}")


def _bsc_rpc_resilient(method: str, params: list) -> dict:
    """Like _bsc_rpc but rotates through several public BSC endpoints with a
    short timeout, so one slow/stalled endpoint cannot stop the block scan.
    Tries every endpoint once (starting from a rotating index); raises only if
    all of them fail."""
    global _bsc_rpc_rotate_idx
    last_err = None
    n = len(BSC_RPC_URLS)
    for i in range(n):
        host = BSC_RPC_URLS[(_bsc_rpc_rotate_idx + i) % n]
        try:
            resp = requests.post(
                host,
                json={"jsonrpc": "2.0", "method": method, "params": params, "id": 1},
                headers={"Content-Type": "application/json"},
                timeout=8,
            )
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                raise ValueError(f"BSC RPC {method} error: {data['error']}")
            _bsc_rpc_rotate_idx = (_bsc_rpc_rotate_idx + i + 1) % n
            return data
        except Exception as e:
            last_err = e
            continue
    raise ValueError(f"all BSC RPC endpoints failed for {method}: {last_err}")


def sync_corporate_bnb_native(db: Session):
    """Record native BNB transfers (in and out) on the corporate BEP-20 wallet.
    BSC has no keyless per-address history API, so we walk our own BSC RPC
    blocks from a persisted cursor (resumed after restarts). The first run
    backfills ~15h; afterwards only new blocks are scanned each pass.
    Throttled to once per minute."""
    import time as _time
    global _bnb_native_corp_sync_last_run
    now = _time.time()
    if _bnb_native_corp_sync_last_run and (now - _bnb_native_corp_sync_last_run) < 60:
        return
    _bnb_native_corp_sync_last_run = now
    try:
        tip_block = int(_bsc_rpc_resilient("eth_blockNumber", [])["result"], 16)
        cursor = _bnb_cursor_blocks()
        if cursor is None:
            start = max(0, tip_block - _BNB_FIRST_RUN_BACKFILL_BLOCKS)
        else:
            start = cursor + 1
        end = tip_block
        if start > end:
            return
        if end - start + 1 > _BNB_MAX_BLOCKS_PER_PASS:
            end = start + _BNB_MAX_BLOCKS_PER_PASS - 1
        existing_keys = set()
        for h, to_addr, frm_addr, amt in db.query(
            models.UsdtTransaction.tx_hash,
            models.UsdtTransaction.to_address,
            models.UsdtTransaction.from_address,
            models.UsdtTransaction.amount,
        ).filter(models.UsdtTransaction.tx_hash != None).all():
            h16 = (h or "")[:16]
            if not h16:
                continue
            try:
                amt_key = round(float(amt), 6)
            except Exception:
                amt_key = None
            existing_keys.add((h16, (to_addr or "").lower(), (frm_addr or "").lower(), amt_key))
        operator = db.query(models.Member).filter(
            models.Member.is_admin == True
        ).order_by(models.Member.created_at.asc()).first()
        if not operator:
            return
        added_in = added_out = 0
        pending = 0
        last_scanned = start - 1
        scanned = 0
        for blk in range(start, end + 1):
            try:
                block = _bsc_rpc_resilient("eth_getBlockByNumber", [hex(blk), True])
            except Exception as e:
                print(f"sync_corporate_bnb_native: RPC failed at block {blk}: {e}")
                break
            for tx in (block.get("result", {}) or {}).get("transactions", []):
                tx_hash = tx.get("hash")
                from_addr = tx.get("from", "") or ""
                to_addr = tx.get("to", "") or ""
                if not tx_hash:
                    continue
                try:
                    amount = Decimal(int(tx.get("value", "0"), 16)) / (Decimal("10") ** 18)
                except Exception:
                    continue
                if amount < MIN_NATIVE_BNB_AMOUNT:
                    continue
                from_l, to_l = from_addr.lower(), to_addr.lower()
                is_out = from_l == _BSC_CORP and to_l != _BSC_CORP
                is_in = to_l == _BSC_CORP and from_l != _BSC_CORP
                if not is_out and not is_in:
                    continue
                try:
                    amt_key = round(float(amount), 6)
                except Exception:
                    amt_key = None
                if (tx_hash[:16], to_l, from_l, amt_key) in existing_keys:
                    continue
                if is_out:
                    desc = f"[EXTERNAL TRANSFER BNB BEP-20] Corporate wallet BNB sent to {to_addr}"
                    added_out += 1
                else:
                    desc = f"[CORPORATE INCOMING BNB BEP-20] {float(amount):.6f} BNB received from {from_addr}"
                    added_in += 1
                db.add(models.UsdtTransaction(
                    member_id=operator.id,
                    tx_type="external_transfer",
                    amount=amount,
                    fee=Decimal("0"),
                    status="completed",
                    tx_hash=tx_hash,
                    to_address=to_addr,
                    from_address=from_addr,
                    description=desc,
                ))
                pending += 1
                existing_keys.add((tx_hash[:16], to_l, from_l, amt_key))
            last_scanned = blk
            scanned += 1
            if scanned % 200 == 0:
                if pending:
                    db.commit()
                    pending = 0
                _bnb_save_cursor(last_scanned)
                _time.sleep(0.02)
        if pending:
            db.commit()
        _bnb_save_cursor(last_scanned)
        if added_in or added_out:
            print(f"sync_corporate_bnb_native: recorded {added_in} incoming + {added_out} outgoing native BNB transfer(s), scanned blocks {start}-{last_scanned}")
    except Exception as e:
        print(f"Error syncing native BNB corporate transfers: {e}")


def _fetch_bep20_transfers_from(address: str, from_block_hex: str = None) -> list:
    """Fetch BEP-20 USDT Transfer logs where the sender == address."""
    from_padded = "0x" + address.lower().replace("0x", "").rjust(64, "0")
    transfer_topic = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    if from_block_hex is None:
        try:
            block = int(_bsc_rpc("eth_blockNumber", [])["result"], 16)
            from_block_hex = hex(max(0, block - 5000))
        except Exception:
            from_block_hex = "0x1"
    params = [{
        "fromBlock": from_block_hex or "0x1",
        "toBlock": "latest",
        "address": BEP20_USDT_CONTRACT,
        "topics": [transfer_topic, from_padded],
    }]
    res = _bsc_rpc("eth_getLogs", params)
    logs = res.get("result") or []
    out = []
    for log in logs:
        topics = log.get("topics", [])
        if len(topics) < 3:
            continue
        to_addr = "0x" + topics[2][-40:]
        amount_units = int(log.get("data", "0x0"), 16)
        out.append({
            "tx_hash": log.get("transactionHash", ""),
            "from": address,
            "to": to_addr,
            "amount": Decimal(amount_units) / (Decimal("10") ** BEP20_USDT_DECIMALS),
            "block": int(log.get("blockNumber", "0x0"), 16),
        })
    return out


# ── BEP-20 auto-sweep (members holding >= $500 BEP-20 USDT on-chain → corporate) ──
_bep20_sweep_last_run = None


def _withdrawal_in_flight(db: Session, member_id) -> bool:
    """True when this member has a pending/processing 2-step withdrawal whose
    intermediate hop (corporate -> member custodial wallet) is on-chain right
    now. Auto-sweeps MUST skip such wallets or they race the withdrawal's
    second hop and strand the funds back at corporate."""
    from datetime import datetime, timezone, timedelta
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=30)
    row = db.query(models.UsdtTransaction).filter(
        models.UsdtTransaction.member_id == member_id,
        models.UsdtTransaction.tx_type == "withdrawal",
        models.UsdtTransaction.status.in_(["pending", "processing"]),
        models.UsdtTransaction.created_at >= cutoff,
    ).first()
    return row is not None


def auto_sweep_bep20_large_wallets(db: Session):
    """Sweep member BEP-20 wallets holding >= $500 on-chain USDT into the corporate
    BEP-20 wallet. Corporate BEP-20 wallet must hold BNB gas."""
    global _bep20_sweep_last_run
    import time as _time
    now = _time.time()
    if _bep20_sweep_last_run and (now - _bep20_sweep_last_run) < 1800:
        return
    _bep20_sweep_last_run = now
    swept = 0
    members = db.query(models.Member).filter(models.Member.usdt_bep20_derivation_index != None).all()
    for m in members:
        if m.usdt_bep20_derivation_index == CORPORATE_BEP20_WALLET_INDEX or not m.usdt_bep20_deposit_address:
            continue
        if _withdrawal_in_flight(db, m.id):
            print(f"[BSC SWEEP] Skipped {m.email}: withdrawal in flight (2-step hop)")
            continue
        try:
            bal = get_bep20_usdt_balance(m.usdt_bep20_deposit_address)
            if bal is not None and bal >= AUTO_SWEEP_MIN_BALANCE:
                resp = requests.post(
                    f"{WALLET_API_URL}/wallet/bep20/sweep",
                    json={"from_index": m.usdt_bep20_derivation_index},
                    timeout=60
                )
                if resp.status_code == 200:
                    swept += 1
                    print(f"[BSC SWEEP] Swept BEP-20 index={m.usdt_bep20_derivation_index} ({m.email}), on-chain balance=${float(bal):.2f}")
                else:
                    print(f"[BSC SWEEP] Sweep failed for index={m.usdt_bep20_derivation_index} ({m.email}): {resp.text[:200]}")
            _time.sleep(0.3)
        except Exception as e:
            print(f"[BSC SWEEP] Error for {m.email}: {e}")
    if swept:
        print(f"[BSC SWEEP] Completed: {swept} BEP-20 wallet(s) swept")
    return swept

# ── Background scheduler: runs sync every 2 minutes for 24/7 deposit detection ──
_sync_thread_started = False
_corp_sync_last_run = None
_auto_sweep_last_run = None

AUTO_SWEEP_MIN_BALANCE = Decimal("500")
AUTO_SWEEP_INTERVAL_SEC = 1800  # run at most every 30 minutes


def _get_onchain_usdt_balance(address: str):
    """Return on-chain USDT balance (float) for a TRC-20 address via TronGrid, or None on error."""
    try:
        from base58 import b58decode_check
        decoded = b58decode_check(address)
        hex_addr = decoded.hex()[2:]
        parameter = hex_addr.rjust(64, '0')
        resp = requests.post(
            'https://api.trongrid.io/wallet/triggerconstantcontract',
            json={
                'contract_address': '41a614f803b6fd780986a42c78ec9c7f77e6ded13c',
                'function_selector': 'balanceOf(address)',
                'parameter': parameter,
                'owner_address': '41a614f803b6fd780986a42c78ec9c7f77e6ded13c'
            },
            timeout=5
        )
        if resp.status_code == 200:
            resJson = resp.json()
            if 'constant_result' in resJson and len(resJson['constant_result']) > 0:
                return int(resJson['constant_result'][0], 16) / 1_000_000
    except Exception as e:
        print(f"[AUTO SWEEP] balance check failed for {address}: {e}")
    return None


def auto_sweep_large_wallets(db: Session):
    """Automatically sweep member wallets holding >= $500 on-chain USDT into the
    corporate wallet, so platform funds don't sit in member deposit addresses."""
    swept = 0
    members = db.query(models.Member).filter(models.Member.usdt_derivation_index != None).all()
    for m in members:
        if m.usdt_derivation_index == CORPORATE_WALLET_INDEX or not m.usdt_deposit_address:
            continue
        if _withdrawal_in_flight(db, m.id):
            print(f"[AUTO SWEEP] Skipped {m.email}: withdrawal in flight (2-step hop)")
            continue
        try:
            bal = _get_onchain_usdt_balance(m.usdt_deposit_address)
            if bal is not None and bal >= float(AUTO_SWEEP_MIN_BALANCE):
                resp = requests.post(
                    f"{WALLET_API_URL}/wallet/sweep",
                    json={"from_index": m.usdt_derivation_index},
                    timeout=60
                )
                if resp.status_code == 200:
                    swept += 1
                    print(f"[AUTO SWEEP] Swept index={m.usdt_derivation_index} ({m.email}), on-chain balance=${bal:.2f}")
                else:
                    print(f"[AUTO SWEEP] Sweep failed for index={m.usdt_derivation_index} ({m.email}): {resp.text[:200]}")
            time.sleep(0.5)  # respect TronGrid rate limits
        except Exception as e:
            print(f"[AUTO SWEEP] Error for {m.email}: {e}")
    if swept:
        print(f"[AUTO SWEEP] Completed: {swept} wallet(s) swept")
    return swept

_bep_delta_state_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "bep20_balance_snapshots.json"
)

def sync_bep20_balance_deltas(db: Session):
    """Guaranteed deposit recorder: watch every member BEP-20 address's USDT
    balance; on any increase, write a UsdtTransaction row (ledger-neutral).
    Works even when public eth_getLogs endpoints are throttled."""
    import json as _json
    try:
        with open(_bep_delta_state_path) as f:
            snap = _json.load(f)
    except Exception:
        snap = {}
    members = db.query(models.Member).filter(
        models.Member.usdt_bep20_deposit_address.isnot(None),
        models.Member.usdt_bep20_deposit_address != ""
    ).all()
    changed = False
    for m in members:
        addr = (m.usdt_bep20_deposit_address or "").strip()
        if not addr.startswith("0x"):
            continue
        bal = get_bep20_usdt_balance(addr)
        if bal is None:
            continue
        key = addr.lower()
        prev = snap.get(key)
        if prev is not None:
            try:
                pb = Decimal(str(prev.get("bal")))
                if bal > pb + Decimal("0.49"):
                    delta = (bal - pb).quantize(Decimal("0.01"))
                    db.add(models.UsdtTransaction(
                        member_id=m.id,
                        tx_type="deposit",
                        amount=float(delta),
                        fee=0,
                        status="completed",
                        tx_hash="",
                        to_address=addr,
                        from_address="on-chain",
                        description=f"[auto-balance-monitor] Incoming BEP-20 USDT detected: +{float(delta):.2f}"
                    ))
                    db.commit()
            except Exception as exc:
                print(f"[delta] compare failed {addr}: {exc}")
        snap[key] = {"bal": str(bal)}
        changed = True
    if changed:
        try:
            with open(_bep_delta_state_path, "w") as f:
                _json.dump(snap, f)
        except Exception as exc:
            print(f"[delta] state save failed: {exc}")

_corp_delta_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corporate_balance_snapshots.json")

def sync_corporate_balance_deltas(db: Session):
    # Watch corporate wallets - any increase >= $0.49 recorded as deposit
    import json as _json
    try:
        with open(_corp_delta_path) as f:
            snap = _json.load(f)
    except Exception:
        snap = {}
    addrs = {
        CORPORATE_TRC20_RECEIVE_ADDRESS: "TRC-20",
        CORPORATE_BEP20_RECEIVE_ADDRESS: "BEP-20",
        CORPORATE_BEP20_WALLET_ADDRESS: "BEP-20",
    }
    try:
        _new_trc = _NEW_CORP_TRC20
        _new_bep = _NEW_CORP_BEP20
        if _new_trc: addrs[_new_trc] = "TRC-20"
        if _new_bep: addrs[_new_bep] = "BEP-20"
    except Exception:
        pass
    changed=False
    # Corporate deposits arrive with no member attached yet — attribute them to
    # the operator admin (same pattern as the other corporate syncs). The
    # member_id column is NOT NULL; writing None here crashed every deposit
    # insert silently (deposits were detected on-chain but never recorded).
    operator = db.query(models.Member).filter(
        models.Member.is_admin == True
    ).order_by(models.Member.created_at.asc()).first()
    for addr, net in addrs.items():
        if not addr: continue
        bal = _get_onchain_usdt_balance(addr) if net=="TRC-20" else get_bep20_usdt_balance(addr)
        if bal is None: continue
        key=addr.lower()
        prev=snap.get(key)
        if prev is not None:
            try:
                pb=__import__('decimal').Decimal(str(prev.get("bal")))
                if bal > pb + __import__('decimal').Decimal("0.49"):
                    delta=(bal-pb).quantize(__import__('decimal').Decimal("0.01"))
                    # Overlap guard: if the transfer-based order-deposit sync
                    # already recorded this inflow (real tx_hash within the last
                    # 30 min), do NOT double-record; just advance the snapshot.
                    recent = db.query(models.UsdtTransaction).filter(
                        models.UsdtTransaction.to_address == addr,
                        models.UsdtTransaction.tx_type == "deposit",
                        models.UsdtTransaction.tx_hash != "",
                        models.UsdtTransaction.created_at >= datetime.utcnow() - __import__('datetime').timedelta(minutes=30),
                    ).all()
                    already_recorded = any(
                        abs(float(t.amount) - float(delta)) < 1.0 for t in recent
                    )
                    if already_recorded:
                        snap[key] = {"bal": str(bal)}
                        changed = True
                        continue
                    if operator is None:
                        raise Exception("no admin member to attribute corporate deposit")
                    db.add(models.UsdtTransaction(
                        member_id=operator.id,
                        tx_type="deposit",
                        amount=float(delta),
                        fee=0,
                        status="completed",
                        tx_hash="",
                        to_address=addr,
                        from_address="external",
                        description="[corp-balance-monitor] " + net + " corporate incoming +" + str(float(delta))
                    ))
                    db.commit()
            except Exception as exc:
                print("[corp-delta] "+addr[:10]+": "+str(exc))
                continue  # do NOT advance the snapshot: retry the delta next pass
        snap[key]={"bal": str(bal)}
        changed=True
    if changed:
        try:
            with open(_corp_delta_path,"w") as f: _json.dump(snap,f)
        except Exception as e:
            print("[corp-delta] save: "+str(e))

def _explorer_link(net: str, tx_hash: str) -> str:
    """Public explorer URL for a transaction (BscScan for BEP-20, TronScan for TRC-20)."""
    if not tx_hash:
        return ""
    return f"https://bscscan.com/tx/{tx_hash}" if net == "BEP-20" else f"https://tronscan.org/#/transaction/{tx_hash}"


def _send_deposit_notifications(db, member, net: str, amount, tx_hash: str, order=None):
    """Internal notification + email when a member's USDT deposit is recorded.

    Message: 'We received USDT $X (network). We will process your order right
    away.' plus the explorer transaction link so the member can verify.
    """
    try:
        link = _explorer_link(net, tx_hash)
        order_note = " We will process your order right away." if order else " We will verify and process it right away."
        db.add(models.Notification(
            member_id=member.id,
            title="USDT Deposit Received",
            content=f"We received USDT {float(amount):,.2f} ({net}).{order_note} TX: {link}"
        ))
    except Exception as exc:
        print(f"[deposit-notify] notification failed for {getattr(member, 'email', '?')}: {exc}")
    try:
        from email_utils import send_email
        link = _explorer_link(net, tx_hash)
        order_line = (
            f"<p>Your order is being processed right away.</p>" if order
            else f"<p>We will verify and process it right away.</p>"
        )
        html = (
            "<html><body style='font-family:Arial, sans-serif; line-height:1.6; color:#333;'>"
            "<div style='max-width:520px; margin:0 auto; padding:20px;'>"
            f"<h2 style='color:#D4AF37;'>USDT Deposit Received</h2>"
            f"<p>Dear {member.full_name or member.email},</p>"
            f"<p>We received <strong>USDT {float(amount):,.2f}</strong> on the {net} network.</p>"
            f"{order_line}"
            f"<p>Verify your transaction on the explorer: "
            f"<a href='{link}' style='color:#D4AF37;'>{link}</a></p>"
            f"<p>Thank you for choosing TeloxLife.</p>"
            "<hr style='border:1px solid #eee; margin:20px 0;'>"
            "<p style='color:#888; font-size:0.8rem;'>TeloxLife | Global Support</p>"
            "</div></body></html>"
        )
        send_email(member.email, "USDT Deposit Received — TeloxLife", html)
    except Exception as exc:
        print(f"[deposit-notify] email failed for {getattr(member, 'email', '?')}: {exc}")


def _complete_order_with_distributions(db, order, member):
    """Complete a PENDING order with the same MLM distribution the admin
    approval endpoint runs (mirror of /api/admin/orders/{id} COMPLETED branch):
    process_purchase + PURCHASE transaction + New-Money fee transactions and
    Center-Head credit."""
    if getattr(order, "status", None) == "COMPLETED":
        return
    try:
        import telox_logic as logic
    except Exception as exc:
        print(f"[order-deposits] cannot import telox_logic: {exc}")
        return
    order.status = "COMPLETED"
    logic.process_purchase(member, float(order.total_amount), db, order=order)
    db.add(models.Transaction(
        member_id=member.id,
        order_id=order.id,
        tx_type='PURCHASE',
        amount=Decimal(str(order.total_amount)),
        currency='USD',
        description=f'Order #{str(order.id)[:8]} - Purchase'
    ))
    if order.pay_new_money and order.pay_new_money > 0:
        NEW_TELOX_PCT = Decimal('0.07')
        NEW_CENTER_PCT = Decimal('0.03')
        new_money_val = Decimal(str(order.pay_new_money))
        db.add(models.Transaction(
            member_id=member.id, order_id=order.id, tx_type='NEW_MONEY_TELOX_FEE',
            amount=-new_money_val * NEW_TELOX_PCT,
            description=f'7% TeloX Fee for New Money portion'
        ))
        db.add(models.Transaction(
            member_id=member.id, order_id=order.id, tx_type='NEW_MONEY_CENTER_FEE',
            amount=-new_money_val * NEW_CENTER_PCT,
            description=f'3% Center Fee for New Money portion'
        ))
        if getattr(member, "center", None):
            center_head = db.query(models.Member).filter(
                func.lower(models.Member.center) == func.lower(member.center),
                models.Member.is_center_role == True
            ).first()
            if center_head:
                center_fee = new_money_val * NEW_CENTER_PCT
                center_head.cash_wallet = (center_head.cash_wallet or Decimal('0')) + center_fee
                center_head.accumulated_income = (center_head.accumulated_income or Decimal('0')) + center_fee
                db.add(models.Transaction(
                    member_id=center_head.id, order_id=order.id, tx_type='AGENT_FEE_INCOME',
                    amount=center_fee,
                    description=f'Center Operational Cost Income: ${center_fee:.2f} from {member.email} New Money portion ${new_money_val:.2f}'
                ))


_corp_in_deposits_last_run = None


def sync_order_deposits(db: Session):
    """Match incoming USDT transfers to the corporate RECEIVE addresses against
    pending orders / registered sending addresses, record them as member
    deposits, notify the member (internal + email with explorer link) and
    auto-complete the matched order (same MLM distribution as admin approval).

    Identification priority:
      1. order.external_from_address == from_addr   (captured at checkout)
      2. member.trc20_address / bep20_address == from_addr  (registered)
    Unmatched transfers are recorded under the operator admin so nothing is
    lost from the admin USDT history; Admin assigns them to orders manually.
    Throttled to once per 90s. Runs before the balance-delta monitor so the
    delta monitor's overlap guard can suppress double recording."""
    global _corp_in_deposits_last_run
    import time as _t
    now = _t.time()
    if _corp_in_deposits_last_run and (now - _corp_in_deposits_last_run) < 90:
        return
    _corp_in_deposits_last_run = now
    try:
        operator = db.query(models.Member).filter(
            models.Member.is_admin == True
        ).order_by(models.Member.created_at.asc()).first()

        # 1. Pending orders keyed by external_from_address + members keyed by
        #    registered sending addresses.
        order_by_ext_addr = {}
        for o in db.query(models.Order).filter(models.Order.status == "PENDING").all():
            if o.external_from_address:
                order_by_ext_addr.setdefault(str(o.external_from_address).strip().lower(), []).append(o)
        member_by_trc = {}
        member_by_bep = {}
        for m in db.query(models.Member).filter(
            (models.Member.trc20_address != None) | (models.Member.bep20_address != None)
        ).all():
            if m.trc20_address:
                member_by_trc[str(m.trc20_address).strip().lower()] = m
            if m.bep20_address:
                member_by_bep[str(m.bep20_address).strip().lower()] = m

        # 2. Fetch incoming transfers on both corporate receive addresses.
        transfers = []  # (net, to_addr, from_addr, amount, tx_hash)
        try:
            for tx in (_fetch_trc20_usdt(CORPORATE_TRC20_RECEIVE_ADDRESS) or []):
                if tx.get("to") != CORPORATE_TRC20_RECEIVE_ADDRESS:
                    continue
                if tx.get("from") in (CORPORATE_WALLET_ADDRESS, _NEW_CORP_TRC20):
                    continue
                if str(tx.get("token_info", {}).get("symbol", "")).upper() != "USDT":
                    continue
                try:
                    amt = Decimal(str(tx.get("value", "0"))) / (Decimal("10") ** int(tx.get("token_info", {}).get("decimals", 6)))
                except Exception:
                    continue
                if amt < MIN_TRACKED_USDT_AMOUNT:
                    continue
                transfers.append(("TRC-20", CORPORATE_TRC20_RECEIVE_ADDRESS, tx.get("from", ""), amt, tx.get("transaction_id") or ""))
        except Exception as exc:
            print(f"[order-deposits] TRC-20 fetch error: {exc}")
        try:
            for tx in _fetch_bep20_transfers_to(CORPORATE_BEP20_RECEIVE_ADDRESS):
                if tx["from"].lower() in (CORPORATE_BEP20_WALLET_ADDRESS.lower(), _NEW_CORP_BEP20.lower()):
                    continue
                if tx["amount"] < MIN_TRACKED_USDT_AMOUNT:
                    continue
                transfers.append(("BEP-20", CORPORATE_BEP20_RECEIVE_ADDRESS, tx["from"], tx["amount"], tx["tx_hash"]))
        except Exception as exc:
            print(f"[order-deposits] BEP-20 fetch error: {exc}")

        # 3. Record + identify + notify + auto-complete.
        recorded = 0
        for net, to_addr, from_addr, amount, tx_hash in transfers:
            if not tx_hash:
                continue
            existing = db.query(models.UsdtTransaction).filter(
                models.UsdtTransaction.tx_hash == tx_hash
            ).first()
            if existing:
                continue
            fkey = from_addr.strip().lower()
            matched_order = None
            for o in order_by_ext_addr.get(fkey, []):
                if o.status == "PENDING":
                    matched_order = o
                    break
            member = None
            if matched_order:
                member = db.query(models.Member).filter(models.Member.id == matched_order.member_id).first()
            else:
                member = member_by_bep.get(fkey) if net == "BEP-20" else member_by_trc.get(fkey)
            member_id = member.id if member else (operator.id if operator else None)
            if member_id is None:
                print("[order-deposits] no member/operator to attribute; skipping")
                continue
            order_ref = f" (order {str(matched_order.id)[:8]})" if matched_order else ""
            db.add(models.UsdtTransaction(
                member_id=member_id,
                tx_type="deposit",
                amount=amount,
                fee=Decimal("0"),
                status="completed",
                tx_hash=tx_hash,
                to_address=to_addr,
                from_address=from_addr,
                description=f"USDT deposit received ({net}): {float(amount):,.2f}{order_ref}"
            ))
            auto_completed = False
            if member:
                _send_deposit_notifications(db, member, net, amount, tx_hash, order=matched_order)
                if matched_order and matched_order.total_amount and amount >= Decimal(str(matched_order.total_amount)) - Decimal("0.01"):
                    _complete_order_with_distributions(db, matched_order, member)
                    auto_completed = True
            db.commit()
            recorded += 1
            target = "order " + str(matched_order.id)[:8] if matched_order else ("member " + member.telox_id if member else "operator")
            print(f"[order-deposits] recorded {net} deposit {float(amount):.2f} from {from_addr} -> {target}{' [auto-completed]' if auto_completed else ''}")
        if recorded:
            # Let the balance-delta monitor know these inflows are already on
            # record by advancing its snapshot to the current balances.
            try:
                import json as _json
                with open(_corp_delta_path) as f:
                    snap = _json.load(f)
                for addr in (CORPORATE_TRC20_RECEIVE_ADDRESS, CORPORATE_BEP20_RECEIVE_ADDRESS):
                    if not addr:
                        continue
                    bal = _get_onchain_usdt_balance(addr) if addr == CORPORATE_TRC20_RECEIVE_ADDRESS else get_bep20_usdt_balance(addr)
                    if bal is not None:
                        snap[addr.lower()] = {"bal": str(bal)}
                with open(_corp_delta_path, "w") as f:
                    _json.dump(snap, f)
            except Exception as exc:
                print(f"[order-deposits] snapshot advance failed: {exc}")
    except Exception as exc:
        print(f"Error syncing order deposits: {exc}")


_treasury_sweep_last_run = None


def treasury_sweep_excess(db: Session):
    """Treasury policy (2026-08-25): keep the disclosed corporate wallet under
    SWEEP_THRESHOLD_USDT; anything above (minus a small operating float) is
    moved to the secured Trust Wallet (SECURED_SWEEP_DEST, BEP-20). TRC-20
    sweeps only when TRC20_SWEEP_DEST is configured. Throttled to once per 15
    minutes; skipped during maintenance or while a withdrawal may be in flight."""
    global _treasury_sweep_last_run
    import time as _t
    now = _t.time()
    if _treasury_sweep_last_run and (now - _treasury_sweep_last_run) < 900:
        return
    _treasury_sweep_last_run = now
    try:
        if usdt_maintenance_active():
            return
        # Skip while a withdrawal broadcast may be in flight (row created in the
        # last 2 minutes and not yet rejected/pending) to avoid racing step-1.
        in_flight = db.query(models.UsdtTransaction).filter(
            models.UsdtTransaction.tx_type == "withdrawal",
            models.UsdtTransaction.created_at >= datetime.utcnow() - __import__('datetime').timedelta(minutes=2),
            models.UsdtTransaction.status.in_(["completed", "failed", "processing"]),
        ).first()
        if in_flight:
            return
        _key = os.getenv("WALLET_API_KEY", "")
        # BEP-20 sweep
        try:
            bal = get_bep20_usdt_balance(CORPORATE_BEP20_RECEIVE_ADDRESS)
            if bal is not None and bal > SWEEP_THRESHOLD_USDT:
                amount = (bal - SWEEP_FLOAT_USDT).quantize(Decimal("0.01"))
                if amount > Decimal("1"):
                    resp = requests.post(
                        f"{WALLET_API_URL}/wallet/bep20/withdraw",
                        json={"from_index": CORPORATE_BEP20_WALLET_INDEX, "to_address": SECURED_SWEEP_DEST, "amount": float(amount)},
                        headers={"X-Internal-Key": _key},
                        timeout=90,
                    )
                    if resp.status_code == 200:
                        tx_hash = resp.json().get("tx_hash", "")
                        operator = db.query(models.Member).filter(models.Member.is_admin == True).order_by(models.Member.created_at.asc()).first()
                        if operator:
                            db.add(models.UsdtTransaction(
                                member_id=operator.id,
                                tx_type="external_transfer",
                                amount=amount,
                                fee=Decimal("0"),
                                status="completed",
                                tx_hash=tx_hash,
                                to_address=SECURED_SWEEP_DEST,
                                from_address=CORPORATE_BEP20_RECEIVE_ADDRESS,
                                description=f"[TREASURY SWEEP] BEP-20 corporate excess {float(amount):,.2f} USDT -> secured wallet (policy: keep < ${float(SWEEP_THRESHOLD_USDT):,.0f})"
                            ))
                            db.commit()
                        print(f"[TREASURY SWEEP] BEP-20 {float(amount)} -> {SECURED_SWEEP_DEST} tx={tx_hash}")
                    else:
                        print(f"[TREASURY SWEEP] BEP-20 withdraw failed: {resp.text[:150]}")
        except Exception as exc:
            print(f"[TREASURY SWEEP] BEP-20 error: {exc}")
        # TRC-20 sweep
        try:
            bal2 = _get_onchain_usdt_balance(CORPORATE_TRC20_RECEIVE_ADDRESS)
            if bal2 is not None and bal2 > SWEEP_THRESHOLD_USDT:
                if not TRC20_SWEEP_DEST:
                    print(f"[TREASURY SWEEP] TRC-20 balance {float(bal2)} exceeds threshold but TRC20_SWEEP_DEST not configured (secured TRON address needed)")
                else:
                    amount2 = (bal2 - SWEEP_FLOAT_USDT).quantize(Decimal("0.01"))
                    if amount2 > Decimal("1"):
                        resp = requests.post(
                            f"{WALLET_API_URL}/wallet/withdraw",
                            json={"from_index": CORPORATE_WALLET_INDEX, "to_address": TRC20_SWEEP_DEST, "amount": float(amount2)},
                            headers={"X-Internal-Key": _key},
                            timeout=90,
                        )
                        if resp.status_code == 200:
                            tx_hash = resp.json().get("tx_hash", "")
                            operator = db.query(models.Member).filter(models.Member.is_admin == True).order_by(models.Member.created_at.asc()).first()
                            if operator:
                                db.add(models.UsdtTransaction(
                                    member_id=operator.id,
                                    tx_type="external_transfer",
                                    amount=amount2,
                                    fee=Decimal("0"),
                                    status="completed",
                                    tx_hash=tx_hash,
                                    to_address=TRC20_SWEEP_DEST,
                                    from_address=CORPORATE_TRC20_RECEIVE_ADDRESS,
                                    description=f"[TREASURY SWEEP] TRC-20 corporate excess {float(amount2):,.2f} USDT -> secured wallet"
                                ))
                                db.commit()
                            print(f"[TREASURY SWEEP] TRC-20 {float(amount2)} -> {TRC20_SWEEP_DEST} tx={tx_hash}")
                        else:
                            print(f"[TREASURY SWEEP] TRC-20 withdraw failed: {resp.text[:150]}")
        except Exception as exc:
            print(f"[TREASURY SWEEP] TRC-20 error: {exc}")
    except Exception as exc:
        print(f"[TREASURY SWEEP] error: {exc}")


_auto_refuel_last_run = None
BNB_REFUEL_MIN = Decimal("0.05")      # BNB below this triggers auto-refuel
BNB_REFUEL_TARGET = Decimal("0.10")   # BNB target after refuel
TRX_REFUEL_MIN = Decimal("25")        # TRX below this triggers auto-refuel
TRX_REFUEL_TARGET = Decimal("60")     # TRX target after refuel
TRX_SOURCE_CANDIDATES = [108, 200, 201, 0, 1, 2, 3, 4, 5]


def _gateway_index_native(index: int, net: str) -> float:
    """Live native (TRX/BNB) balance for a gateway derivation index."""
    try:
        r = requests.get(
            f"{WALLET_API_URL}/wallet/balance",
            params={
                "derivation_index": index,
                "trc20_derivation_index": index,
                "bep20_derivation_index": index,
            },
            headers={"X-Internal-Key": os.getenv("WALLET_API_KEY", "")},
            timeout=10,
        )
        if r.status_code == 200:
            for n in r.json().get("networks", []):
                if n.get("network") == net:
                    return float(n.get("native_balance") or 0.0)
    except Exception as e:
        print(f"[AUTO-REFUEL] balance probe failed idx={index} {net}: {e}")
    return 0.0


def auto_refuel_gas(db: Session):
    """Keep corporate gas topped up automatically so payouts never stall.

    - BNB: transferred from sibling custodial index 108 via the gateway's
      /wallet/bep20/refuel when the corporate BEP-20 balance is below
      BNB_REFUEL_MIN (target BNB_REFUEL_TARGET).
    - TRX: transferred from the TRX-richest candidate index via
      /wallet/send-trx when the corporate TRC-20 balance is below
      TRX_REFUEL_MIN (target TRX_REFUEL_TARGET).
    Throttled to once per 30 minutes; skipped during maintenance. Failures are
    logged and surfaced to the admin gas modal so a manual top-up can be made
    when the sibling source wallet is dry."""
    global _auto_refuel_last_run
    import time as _t
    now = _t.time()
    if _auto_refuel_last_run and (now - _auto_refuel_last_run) < 1800:
        return
    _auto_refuel_last_run = now
    try:
        if usdt_maintenance_active():
            return
        _key = os.getenv("WALLET_API_KEY", "")
        # BNB refuel
        try:
            bnb = float(get_bnb_balance(CORPORATE_BEP20_RECEIVE_ADDRESS) or 0.0)
            if bnb < float(BNB_REFUEL_MIN):
                resp = requests.post(
                    f"{WALLET_API_URL}/wallet/bep20/refuel",
                    json={
                        "corporate_index": CORPORATE_BEP20_WALLET_INDEX,
                        "target_bnb": float(BNB_REFUEL_TARGET),
                        "source_candidates": [108],
                    },
                    headers={"X-Internal-Key": _key},
                    timeout=180,
                )
                if resp.status_code == 200:
                    print(f"[AUTO-REFUEL] BNB refueled (target {float(BNB_REFUEL_TARGET)}): {resp.text[:120]}")
                else:
                    print(f"[AUTO-REFUEL] BNB refuel failed (bnb={bnb}): {resp.text[:150]}")
            else:
                print(f"[AUTO-REFUEL] BNB ok ({bnb:.4f})")
        except Exception as exc:
            print(f"[AUTO-REFUEL] BNB error: {exc}")
        # TRX refuel
        try:
            trx = _gateway_index_native(CORPORATE_WALLET_INDEX, "trc20")
            if trx < float(TRX_REFUEL_MIN):
                source = None
                for idx in TRX_SOURCE_CANDIDATES:
                    if _gateway_index_native(idx, "trc20") >= float(TRX_REFUEL_TARGET):
                        source = idx
                        break
                if source is None:
                    print(f"[AUTO-REFUEL] TRX low ({trx:.1f}) but no TRX-rich sibling found — manual top-up needed")
                else:
                    amt = max(float(TRX_REFUEL_TARGET) - trx, 5.0)
                    resp = requests.post(
                        f"{WALLET_API_URL}/wallet/send-trx",
                        json={"from_index": source, "to_address": CORPORATE_TRC20_RECEIVE_ADDRESS, "amount": amt},
                        headers={"X-Internal-Key": _key},
                        timeout=120,
                    )
                    if resp.status_code == 200:
                        print(f"[AUTO-REFUEL] TRX refueled {amt:.0f} from idx {source}: {resp.json().get('tx_hash', '')}")
                    else:
                        print(f"[AUTO-REFUEL] TRX refuel failed (trx={trx:.1f}): {resp.text[:150]}")
            else:
                print(f"[AUTO-REFUEL] TRX ok ({trx:.1f})")
        except Exception as exc:
            print(f"[AUTO-REFUEL] TRX error: {exc}")
    except Exception as exc:
        print(f"[AUTO-REFUEL] error: {exc}")


def _background_sync_loop():
    """Background thread that syncs deposits from TronGrid every 2 minutes."""
    global _auto_sweep_last_run, _bep20_sweep_last_run
    while True:
        try:
            time.sleep(120)  # Wait 2 minutes between syncs
            db = next(database.get_db())
            try:
                sync_paid_invoices_from_gateway(db)
                sync_corporate_outgoing_transfers(db)
                sync_wallet_issuance_deposits(db)
                # BEP-20 (BSC) syncs
                sync_bep20_issuance_deposits(db)
                sync_bep20_member_deposits(db)
                sync_bep20_corporate_outgoing(db)
                sync_bep20_corporate_incoming(db)
                sync_order_deposits(db)
                sync_bep20_balance_deltas(db)
                sync_corporate_balance_deltas(db)
                treasury_sweep_excess(db)
                auto_refuel_gas(db)
                # Native corporate coin flows (TRX / BNB) for the accounting feed
                sync_corporate_trx_native(db)
                sync_corporate_bnb_native(db)
                # Auto-issue wallets from Cash when the setup fee can be covered
                if not usdt_maintenance_active():
                    auto_complete_pending_wallet_issuances(db)
                # Auto-sweep member wallets holding >= $500 (throttled to every 30 min)
                now = time.time()
                if not usdt_maintenance_active():
                    if not _auto_sweep_last_run or (now - _auto_sweep_last_run) >= AUTO_SWEEP_INTERVAL_SEC:
                        _auto_sweep_last_run = now
                        auto_sweep_large_wallets(db)
                    if not _bep20_sweep_last_run or (now - _bep20_sweep_last_run) >= AUTO_SWEEP_INTERVAL_SEC:
                        _bep20_sweep_last_run = now
                        auto_sweep_bep20_large_wallets(db)
            except Exception as e:
                print(f"Background USDT sync error: {e}")
            finally:
                db.close()
        except Exception as e:
            print(f"Background USDT sync loop error: {e}")
            time.sleep(30)  # Wait 30s on error before retrying

# ── Cached TronGrid data for corporate wallet balances ──
_trongrid_cache = {
    "usdt_balance": 0.0,
    "trx_balance": 0.0,
    "staked_energy_trx": 0.0,
    "available_energy": 0,
    "energy_limit": 0,
    "last_updated": None,
    "error": None
}
_trongrid_cache_lock = threading.Lock()
_trongrid_refresh_started = False

def _refresh_trongrid_cache():
    """Fetches USDT balance, TRX balance, and energy info from TronGrid
    and stores results in _trongrid_cache. Runs in a background thread.

    On a failed or rate-limited fetch, previous known-good values are
    preserved instead of being clobbered with zeros."""
    with _trongrid_cache_lock:
        prev = dict(_trongrid_cache)
    usdt_balance = Decimal(str(prev.get("usdt_balance", 0)))
    trx_balance = Decimal(str(prev.get("trx_balance", 0)))
    staked_energy_trx = Decimal(str(prev.get("staked_energy_trx", 0)))
    available_energy = prev.get("available_energy", 0)
    energy_limit_val = prev.get("energy_limit", 0)
    error_msg = None

    # 1. Fetch USDT Balance
    try:
        hex_addr = "aa472d80fc0775ee55dbb35c17fcafc595df0e22"
        parameter = hex_addr.rjust(64, '0')
        resp = requests.post(
            'https://api.trongrid.io/wallet/triggerconstantcontract',
            json={
                'contract_address': '41a614f803b6fd780986a42c78ec9c7f77e6ded13c',
                'function_selector': 'balanceOf(address)',
                'parameter': parameter,
                'owner_address': '41a614f803b6fd780986a42c78ec9c7f77e6ded13c'
            },
            headers=_trongrid_headers(),
            timeout=10
        )
        if resp.status_code == 200:
            resJson = resp.json()
            if 'constant_result' in resJson and len(resJson['constant_result']) > 0:
                hexVal = resJson['constant_result'][0]
                usdt_balance = (Decimal(int(hexVal, 16)) / Decimal("1000000")).quantize(Decimal("0.01"))
        else:
            error_msg = f"USDT balance HTTP {resp.status_code}"
    except Exception as e:
        error_msg = f"USDT balance error: {e}"
        print(f"[TronGrid Cache] Error fetching USDT balance: {e}")

    # 2. Fetch TRX and Staked TRX
    try:
        resp = requests.get('https://api.trongrid.io/v1/accounts/TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu', headers=_trongrid_headers(), timeout=10)
        if resp.status_code == 200:
            resJson = resp.json()
            if resJson and resJson.get('data') and len(resJson['data']) > 0:
                acct = resJson['data'][0]
                trx_balance = (Decimal(str(acct.get('balance', 0))) / Decimal("1000000")).quantize(Decimal("0.01"))
                if 'frozenV2' in acct and isinstance(acct['frozenV2'], list):
                    for item in acct['frozenV2']:
                        if item.get('type') == 'ENERGY':
                            staked_energy_trx = (Decimal(str(item.get('amount', 0))) / Decimal("1000000")).quantize(Decimal("0.01"))
        else:
            if error_msg:
                error_msg += f"; TRX balance HTTP {resp.status_code}"
            else:
                error_msg = f"TRX balance HTTP {resp.status_code}"
    except Exception as e:
        if error_msg:
            error_msg += f"; TRX balance error: {e}"
        else:
            error_msg = f"TRX balance error: {e}"
        print(f"[TronGrid Cache] Error fetching TRX balance: {e}")

    # 3. Fetch Energy Resources
    try:
        resp = requests.post(
            'https://api.trongrid.io/wallet/getaccountresource',
            json={'address': '41aa472d80fc0775ee55dbb35c17fcafc595df0e22'},
            headers=_trongrid_headers(),
            timeout=10
        )
        if resp.status_code == 200:
            res = resp.json()
            energy_limit_val = int(res.get('EnergyLimit', 0))
            used = int(res.get('EnergyUsed', 0))
            available_energy = max(0, energy_limit_val - used)
        else:
            if error_msg:
                error_msg += f"; Energy HTTP {resp.status_code}"
            else:
                error_msg = f"Energy HTTP {resp.status_code}"
    except Exception as e:
        if error_msg:
            error_msg += f"; Energy error: {e}"
        else:
            error_msg = f"Energy error: {e}"
        print(f"[TronGrid Cache] Error fetching energy: {e}")

    # Update the cache atomically
    with _trongrid_cache_lock:
        _trongrid_cache["usdt_balance"] = float(usdt_balance)
        _trongrid_cache["trx_balance"] = float(trx_balance)
        _trongrid_cache["staked_energy_trx"] = float(staked_energy_trx)
        _trongrid_cache["available_energy"] = available_energy
        _trongrid_cache["energy_limit"] = energy_limit_val
        _trongrid_cache["last_updated"] = datetime.now(timezone.utc).isoformat()
        _trongrid_cache["error"] = error_msg
    print(f"[TronGrid Cache] Refreshed: USDT={float(usdt_balance)}, TRX={float(trx_balance)}, Energy={available_energy}/{energy_limit_val}{' [rate-limited: held last-good]' if error_msg else ''}")

def _trongrid_cache_loop():
    """Background thread that refreshes TronGrid balances every 120 seconds."""
    # Immediate first fetch on startup
    _refresh_trongrid_cache()
    while True:
        try:
            time.sleep(120)
            _refresh_trongrid_cache()
        except Exception as e:
            print(f"[TronGrid Cache] Loop error: {e}")
            time.sleep(10)

def start_trongrid_cache():
    """Start the TronGrid cache refresh thread (called once on app startup)."""
    global _trongrid_refresh_started
    if _trongrid_refresh_started:
        return
    _trongrid_refresh_started = True
    t = threading.Thread(target=_trongrid_cache_loop, daemon=True)
    t.start()
    print("✅ TronGrid balance cache started (refreshes every 120s)")

def start_background_sync():
    """Start the background sync thread (called once on app startup)."""
    global _sync_thread_started
    if _sync_thread_started:
        return
    _sync_thread_started = True
    t = threading.Thread(target=_background_sync_loop, daemon=True)
    t.start()
    print("✅ USDT background sync started (every 2 minutes)")
    # Also start the TronGrid cache refresh
    start_trongrid_cache()

@usdt_router.get("/api/wallet/usdt-info")
def get_usdt_info(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    sync_paid_invoices_from_gateway(db, member_id=current_user.id)
    txs = db.query(models.UsdtTransaction).filter(
        models.UsdtTransaction.member_id == current_user.id
    ).order_by(models.UsdtTransaction.created_at.desc()).limit(50).all()
    # ── Live on-chain balances: prefer the wallet-gateway aggregate (TRC+BEP), ──
    # ── fall back to the local on-box probes. ──
    trc_balance = bep_balance = total = None
    try:
        resp = requests.get(
            f"{WALLET_API_URL}/wallet/balance",
            params={
                "derivation_index": current_user.usdt_derivation_index or 0,
                "trc20_derivation_index": current_user.usdt_derivation_index or 0,
                "bep20_derivation_index": current_user.usdt_bep20_derivation_index or current_user.usdt_derivation_index or 0,
            },
            timeout=15,
        )
        if resp.status_code == 200:
            j = resp.json()
            total = j.get("total_usdt")
            for net in (j.get("networks") or []):
                if net.get("network") == "trc20":
                    trc_balance = net.get("usdt_balance")
                elif net.get("network") == "bep20":
                    bep_balance = net.get("usdt_balance")
    except Exception as exc:
        print(f"[BAL] wallet-balance API failed for {current_user.email}: {exc}")
    if trc_balance is None:
        trc_balance = _get_onchain_usdt_balance(current_user.usdt_deposit_address) if current_user.usdt_deposit_address else None
    if bep_balance is None:
        bep_balance = get_bep20_usdt_balance(current_user.usdt_bep20_deposit_address) if current_user.usdt_bep20_deposit_address else None

    # ── On-chain BEP-20 transfers via BscScan (full history) so the Wallet tab ──
    # ── reflects BEP-20 activity even if it predates the local log cursor. ──
    def _bscscan_tokentx(addr, direction):
        """BEP-20 USDT transfer history via direct BSC eth_getLogs (Etherscan V1 is dead).
        Scans the recent window and returns rows shaped like the old BscScan output."""
        try:
            topic = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
            pad = "0x" + str(addr).lower().replace("0x", "").rjust(64, "0")
            if direction == "in":
                topics = [topic, None, pad]
            else:
                topics = [topic, pad, None]
            latest = int(_bsc_rpc("eth_blockNumber", [])["result"], 16)
            # Free nodes reject wide getLogs ranges — scan in <=10k-block chunks,
            # newest first, stop once we have enough rows or hit the window cap.
            CHUNK = 2000
            MAX_CHUNKS = 12
            deadline = time.time() + 22
            out_logs = []
            hi = latest
            for _ci in range(MAX_CHUNKS):
                lo = max(0, hi - CHUNK + 1)
                try:
                    params = [{
                        "fromBlock": hex(lo),
                        "toBlock": hex(hi),
                        "address": BEP20_USDT_CONTRACT,
                        "topics": topics,
                    }]
                    out_logs.extend(_bsc_rpc("eth_getLogs", params).get("result") or [])
                except Exception as ce:
                    print(f"[tokentx] chunk {lo}-{hi} failed: {ce}")
                if len(out_logs) >= 100 or lo == 0 or time.time() > deadline:
                    break
                time.sleep(0.15)
                hi = lo - 1
            logs = out_logs[:60]
            out = []
            for lg in logs:
                tx_topics = lg.get("topics", [])
                if len(tx_topics) < 3:
                    continue
                frm = "0x" + tx_topics[1][-40:]
                to = "0x" + tx_topics[2][-40:]
                try:
                    amt_units = int(lg.get("data", "0x0"), 16)
                    amt = float(amt_units) / (10 ** BEP20_USDT_DECIMALS)
                except Exception:
                    continue
                blk = int(lg.get("blockNumber", "0x0"), 16)
                bts = _bsc_rpc("eth_getBlockByNumber", [lg.get("blockNumber"), False]).get("timestamp")
                ts = int(bts, 16) if isinstance(bts, str) else int(time.time())
                out.append({
                    "tx_hash": lg.get("transactionHash", ""),
                    "from": frm,
                    "to": to,
                    "amount": amt,
                    "created_at": format_dt(datetime.fromtimestamp(ts, tz=timezone.utc)),
                })
            return out
        except Exception as exc:
            print(f"[tokentx] getLogs failed ({direction}): {exc}")
            return []

    bep_txs = []
    if current_user.usdt_bep20_deposit_address:
        try:
            for tx in _bscscan_tokentx(current_user.usdt_bep20_deposit_address, "in"):
                bep_txs.append({
                    "tx_type": "deposit",
                    "amount": tx["amount"],
                    "fee": 0.0,
                    "status": "completed",
                    "tx_hash": tx["tx_hash"],
                    "to_address": tx["to"],
                    "from_address": tx["from"],
                    "description": "[BEP-20] On-chain USDT received (Transfer)",
                    "created_at": tx["created_at"],
                })
            for tx in _bscscan_tokentx(current_user.usdt_bep20_deposit_address, "out"):
                bep_txs.append({
                    "tx_type": "withdrawal",
                    "amount": tx["amount"],
                    "fee": 0.0,
                    "status": "completed",
                    "tx_hash": tx["tx_hash"],
                    "to_address": tx["to"],
                    "from_address": tx["from"],
                    "description": "[BEP-20] On-chain USDT sent (Transfer)",
                    "created_at": tx["created_at"],
                })
        except Exception as exc:
            print(f"[BEP-20] on-chain tx fetch failed for {current_user.email}: {exc}")

    db_txs = [{
            "id": str(t.id),
            "tx_type": t.tx_type,
            "amount": float(t.amount),
            "fee": float(t.fee or 0),
            "status": t.status,
            "tx_hash": t.tx_hash,
            "to_address": t.to_address,
            "from_address": t.from_address,
            "description": t.description,
            "created_at": format_dt(t.created_at)
        } for t in txs]

    # Merge on-chain BEP-20 rows ahead of ledger rows; de-duplicate by tx_hash.
    seen = set()
    merged = []
    for tx in bep_txs + db_txs:
        key = (tx.get("tx_hash") or "")
        if key and key in seen:
            continue
        if key:
            seen.add(key)
        merged.append(tx)
    merged = merged[:50]

    if usdt_maintenance_active():
        # Redact all balances/addresses/transactions during maintenance.
        return {
            "maintenance": True,
            "maintenance_message": USDT_MAINTENANCE_MSG,
            "deposit_address": None,
            "derivation_index": None,
            "wallet_status": "none",
            "wallet_network": current_user.usdt_wallet_network or "TRC-20",
            "balance": None,
            "total_balance": None,
            "trc20_balance": None,
            "bep20_balance": None,
            "usdt_wallet_address": None,
            "bep20_deposit_address": None,
            "bep20_derivation_index": None,
            "bep20_wallet_status": "none",
            "bep20_wallet_address": None,
            "transactions": [],
            "corporate_receive_trc20": CORPORATE_TRC20_RECEIVE_ADDRESS,
            "corporate_receive_bep20": CORPORATE_BEP20_RECEIVE_ADDRESS,
        }

    # A wallet is "new" (post-incident) if:
    # 1. It was re-issued via Path B (WALLET_REPLACED transaction exists), OR
    # 2. Its derivation index is >= 1000 (new re-issue assigns high indices)
    # Old wallets have derivation indices < 1000 (e.g., 5, 108, etc.)
    trc20_replaced = db.query(models.Transaction).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type == "WALLET_REPLACED",
        models.Transaction.description.like("%TRC-20%")
    ).first() is not None
    
    bep20_replaced = db.query(models.Transaction).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type == "WALLET_REPLACED",
        models.Transaction.description.like("%BEP-20%")
    ).first() is not None

    trc20_is_new = trc20_replaced or (current_user.usdt_derivation_index is not None and current_user.usdt_derivation_index >= 1000)
    bep20_is_new = bep20_replaced or (current_user.usdt_bep20_derivation_index is not None and current_user.usdt_bep20_derivation_index >= 1000)

    # Filter transactions: only show transactions for NEW wallets
    # Old wallet transactions are archived and should not be shown
    # Exception: members with registered external wallets (e.g. wcl392700) see their payout history even without a custodial wallet
    has_external_wallet = bool((current_user.usdt_wallet_address or "").strip() or (current_user.usdt_bep20_wallet_address or "").strip())
    filtered_transactions = []
    if trc20_is_new and bep20_is_new:
        filtered_transactions = merged
    elif trc20_is_new:
        filtered_transactions = [tx for tx in merged if _tx_network(tx) != 'BEP-20']
    elif bep20_is_new:
        filtered_transactions = [tx for tx in merged if _tx_network(tx) != 'TRC-20']
    elif has_external_wallet:
        filtered_transactions = merged
    else:
        filtered_transactions = []

    return {
        "maintenance": usdt_maintenance_active(),
        "maintenance_message": USDT_MAINTENANCE_MSG if usdt_maintenance_active() else None,
        "deposit_address": current_user.usdt_deposit_address if trc20_is_new else None,
        "derivation_index": current_user.usdt_derivation_index if trc20_is_new else None,
        "wallet_status": current_user.usdt_wallet_status or "none" if trc20_is_new else "reissued",
        "wallet_network": current_user.usdt_wallet_network or "TRC-20",
        "balance": float(current_user.crypto_wallet or 0),
        "total_balance": total,
        "trc20_balance": trc_balance if trc20_is_new else 0,
        "bep20_balance": bep_balance if bep20_is_new else 0,
        "usdt_wallet_address": current_user.usdt_wallet_address if trc20_is_new else None,
        "bep20_deposit_address": current_user.usdt_bep20_deposit_address if bep20_is_new else None,
        "bep20_derivation_index": current_user.usdt_bep20_derivation_index if bep20_is_new else None,
        "bep20_wallet_status": current_user.usdt_bep20_wallet_status or "none" if bep20_is_new else "reissued",
        "bep20_wallet_address": current_user.usdt_bep20_wallet_address if bep20_is_new else None,
        "transactions": filtered_transactions,
        "trc20_is_new": trc20_is_new,
        "bep20_is_new": bep20_is_new,
        "wallets_reissued": trc20_replaced or bep20_replaced,
        # TeloX corporate USDT receive addresses (members send deposits here)
        "corporate_receive_trc20": CORPORATE_TRC20_RECEIVE_ADDRESS,
        "corporate_receive_bep20": CORPORATE_BEP20_RECEIVE_ADDRESS,
    }

@usdt_router.post("/api/wallet/usdt-withdraw")
def usdt_withdraw(req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """External withdrawal: send USDT to member's designated external wallet.
    Supports TRC-20 (Tron, T-address) and BEP-20 (BSC, 0x address) destinations.
    Fee: $5 first time, $3 subsequent (flat fee). Minimum USDT balance: $100."""
    usdt_maintenance_guard()
    amount = Decimal(str(req.get("amount", 0)))
    to_address = req.get("to_address", "").strip()

    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")
    if amount < MIN_EXTERNAL_WITHDRAWAL_AMOUNT:
        raise HTTPException(status_code=400, detail=f"Minimum withdrawal amount is {float(MIN_EXTERNAL_WITHDRAWAL_AMOUNT)} USDT")

    # Detect network from the destination address format
    if to_address.startswith("0x") and len(to_address) == 42:
        network = "BEP-20"
    elif len(to_address) == 34 and to_address[0] == "T":
        network = "TRC-20"
    else:
        raise HTTPException(status_code=400, detail="Invalid destination address. Use a TRC-20 address (T...) or BEP-20 address (0x...).")

    fee = get_external_withdrawal_fee(db, current_user.id)
    gas_fee = GAS_FEE_TRC20_USDT if network == "TRC-20" else GAS_FEE_BEP20_USDT
    total_deduction = amount + fee + gas_fee
    gas_info = member_wallet_gas_info(current_user, network)

    current_balance = Decimal(str(current_user.crypto_wallet or 0))
    if amount + fee > current_balance:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient USDT balance. Required: {float(amount + fee)} USDT (amount {float(amount)} + fee {float(fee)}), Available: {float(current_balance)} USDT"
        )

    # Deduct amount + flat withdrawal fee from crypto_wallet, then the flat gas fee
    # (from crypto_wallet first, falling back to cash_wallet)
    current_user.crypto_wallet = (current_balance - amount - fee).quantize(Decimal("0.000001"))
    gas_split = {"usdt": Decimal("0"), "cash": Decimal("0")}
    try:
        gas_split = _charge_member_gas_fee(current_user, gas_fee)
    except ValueError as e:
        current_user.crypto_wallet = current_balance
        raise HTTPException(status_code=400, detail=str(e))

    usdt_tx = models.UsdtTransaction(
        member_id=current_user.id,
        tx_type="withdrawal",
        amount=amount,
        fee=fee + gas_fee,
        status="completed",
        to_address=to_address,
        description=f"External withdrawal: {float(amount)} USDT to {to_address} via 2-step routing (corporate → member wallet → external), flat fee: ${float(fee)}, gas fee: ${float(gas_fee)}"
    )
    db.add(usdt_tx)

    tx = models.Transaction(
        member_id=current_user.id,
        tx_type="USDT_WITHDRAWAL",
        amount=-float(total_deduction),
        description=f"External USDT withdrawal: {float(amount)} USDT to {to_address}, fee ${float(fee)}, gas fee ${float(gas_fee)}"
    )
    db.add(tx)

    notification = models.Notification(
        member_id=current_user.id,
        title="USDT Withdrawal Processed",
        content=f"Your withdrawal of {float(amount)} USDT to {to_address} has been processed. Fee: ${float(fee)}, Gas fee: ${float(gas_fee)}."
    )
    db.add(notification)

    # 2-step broadcast: corporate → member custodial wallet → external destination
    tx_hash = "manual"
    broadcast_success = False
    broadcast_error = ""
    try:
        step1_hash, step2_hash = two_step_external_withdraw(
            current_user, network, to_address, amount, gas_info["fund_amount"]
        )
        tx_hash = step2_hash
        broadcast_success = True
    except Exception as e:
        broadcast_error = str(e)

    if not broadcast_success:
        current_user.crypto_wallet = (Decimal(str(current_user.crypto_wallet or 0)) + amount + fee).quantize(Decimal("0.000001"))
        _refund_member_gas_fee(current_user, gas_split)
        usdt_tx.status = "failed"
        usdt_tx.tx_hash = "pending_trx"
        usdt_tx.description += f" (Broadcast Failed: {broadcast_error})"
    else:
        usdt_tx.tx_hash = tx_hash

    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="USDT_WITHDRAWAL",
        target_id=str(usdt_tx.id),
        action="EXTERNAL_WITHDRAWAL",
        new_value=f"Amount: {float(amount)}, Fee: ${float(fee)}, Gas Fee: ${float(gas_fee)}, To: {to_address} ({network}), 2-step routed, Success: {broadcast_success}, Hash: {usdt_tx.tx_hash}"
    )
    db.add(admin_log)
    db.commit()

    if not broadcast_success:
        raise HTTPException(
            status_code=502,
            detail=f"Withdrawal broadcast failed: {broadcast_error}. Your balance has been refunded."
        )

    return {
        "success": True,
        "network": network,
        "message": f"Withdrawal processed successfully! Fee: ${float(fee)} USDT, Gas fee: ${float(gas_fee)} USDT",
        "tx_id": str(usdt_tx.id),
        "amount": float(amount),
        "fee": float(fee),
        "gas_fee": float(gas_fee),
        "total_fee": float(fee + gas_fee),
        "tx_hash": usdt_tx.tx_hash
    }


@usdt_router.post("/api/wallet/unified-withdraw")
def unified_withdraw(req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Single tidy entry point for all member payouts.

    destination_type:
      - "external": on-chain USDT to any TRC-20/BEP-20 address
      - "member":   on-chain P2P to another TeloX member

    Funding is transparent: the USDT ledger balance is used first; any shortfall
    is auto-converted from the Cash Wallet at the standard 2% exchange fee and
    logged as CASH_USDT_EXCHANGE. Funding + payout commit atomically because the
    underlying handlers perform the single db.commit()."""
    usdt_maintenance_guard()
    from decimal import ROUND_UP

    EXCHANGE_FEE_PCT = Decimal("0.02")
    amount = Decimal(str(req.get("amount", 0)))
    dest = str(req.get("destination_type", "")).strip().lower()
    to_address = str(req.get("to_address", "") or "").strip()
    recipient_identifier = str(req.get("recipient", "") or "").strip()

    if amount < MIN_EXTERNAL_WITHDRAWAL_AMOUNT:
        raise HTTPException(status_code=400, detail=f"Minimum withdrawal amount is {float(MIN_EXTERNAL_WITHDRAWAL_AMOUNT)} USDT")
    if getattr(current_user, "is_frozen", False):
        raise HTTPException(status_code=403, detail="Your account is frozen. Withdrawals are disabled.")
    try:
        import logic as _logic
        if _logic.is_in_probation(current_user, db):
            raise HTTPException(status_code=403, detail="Account is in 14-day probation period after first purchase. Payouts are disabled.")
    except HTTPException:
        raise
    except Exception:
        pass  # probation module unavailable in this context; downstream checks still apply

    if dest == "external":
        if to_address.startswith("0x") and len(to_address) == 42:
            network = "BEP-20"
            gas_fee = GAS_FEE_BEP20_USDT
        elif len(to_address) == 34 and to_address[0] == "T":
            network = "TRC-20"
            gas_fee = GAS_FEE_TRC20_USDT
        else:
            raise HTTPException(status_code=400, detail="Invalid destination address. Use a TRC-20 address (T...) or BEP-20 address (0x...).")
        fee = get_external_withdrawal_fee(db, current_user.id)
        required = amount + fee + gas_fee
    elif dest == "member":
        if not recipient_identifier:
            raise HTTPException(status_code=400, detail="Please specify the recipient (email, TeloX ID, username, or USDT wallet address)")
        required = (amount * Decimal("1.08")).quantize(Decimal("0.01"))  # amount + 8% internal fees
    else:
        raise HTTPException(status_code=400, detail="Unknown destination type")

    crypto_bal = Decimal(str(current_user.crypto_wallet or 0))
    exchange_amt = Decimal("0")
    shortfall = required - crypto_bal
    if shortfall > 0:
        cash_needed = (shortfall / (Decimal("1") - EXCHANGE_FEE_PCT)).quantize(Decimal("0.01"), rounding=ROUND_UP)
        cash_bal = Decimal(str(current_user.cash_wallet or 0))
        if cash_bal < cash_needed:
            raise HTTPException(
                status_code=400,
                detail=(f"Insufficient combined balance. Need {float(required)} USDT total "
                        f"(have {float(crypto_bal)} USDT + would need ${float(cash_needed)} cash at 2% exchange), "
                        f"cash available: ${float(cash_bal)}.")
            )
        ex_fee = (cash_needed * EXCHANGE_FEE_PCT).quantize(Decimal("0.01"))
        net_usdt = cash_needed - ex_fee
        current_user.cash_wallet = (cash_bal - cash_needed).quantize(Decimal("0.01"))
        current_user.crypto_wallet = (crypto_bal + net_usdt).quantize(Decimal("0.000001"))
        db.add(models.Transaction(
            member_id=current_user.id,
            tx_type="CASH_USDT_EXCHANGE",
            amount=-float(cash_needed),
            currency="USD",
            description=f"Auto cash->USDT funding for unified withdrawal: ${float(cash_needed):.2f} at 2% fee (${float(ex_fee):.2f}) credited {float(net_usdt):.2f} USDT"
        ))
        exchange_amt = cash_needed
    # NOTE: no commit here — usdt_withdraw / usdt_internal_payout commit at the end,
    # so funding + payout land atomically; any earlier failure rolls back both.

    if dest == "external" and amount >= ADMIN_APPROVAL_WITHDRAWAL_MIN:
        # ── Payout policy (2026-08-25): >= $1,000 requires admin approval. ──
        # Reserve amount + fee, create a pending withdrawal for the admin
        # review list (/api/admin/usdt-withdrawals). Gas is charged at
        # approval time; a reject refunds amount + fee (existing admin flow).
        if amount + fee > Decimal(str(current_user.crypto_wallet or 0)):
            raise HTTPException(status_code=400, detail=f"Insufficient USDT balance. Required: {float(amount + fee)} USDT (amount + fee), Available: {float(current_user.crypto_wallet or 0)} USDT")
        current_user.crypto_wallet = (Decimal(str(current_user.crypto_wallet or 0)) - amount - fee).quantize(Decimal("0.000001"))
        wd = models.UsdtTransaction(
            member_id=current_user.id,
            tx_type="withdrawal",
            amount=amount,
            fee=fee,
            status="pending",
            to_address=to_address,
            from_address="",
            description=f"External withdrawal: {float(amount)} USDT to {to_address} — awaiting admin approval (>= $1,000). Flat fee: ${float(fee)}"
        )
        db.add(wd)
        db.add(models.Transaction(
            member_id=current_user.id,
            tx_type="USDT_WITHDRAWAL",
            amount=-float(amount + fee),
            description=f"External USDT withdrawal (pending approval): {float(amount)} USDT to {to_address}, fee ${float(fee)}"
        ))
        db.add(models.Notification(
            member_id=current_user.id,
            title="USDT Withdrawal Pending Approval",
            content=f"Your withdrawal of {float(amount)} USDT to {to_address} requires admin approval. Funds are reserved. You will be notified once approved or rejected."
        ))
        for adm in db.query(models.Member).filter(models.Member.is_admin == True).all():
            db.add(models.Notification(
                member_id=adm.id,
                title="USDT Withdrawal Requires Approval",
                content=f"{current_user.email} ({current_user.telox_id}) requested withdrawal of {float(amount)} USDT to {to_address}. Review in Admin → USDT Withdrawals."
            ))
        db.commit()
        return {
            "success": True,
            "pending": True,
            "message": f"Withdrawal of {float(amount)} USDT submitted for admin approval (>= $1,000). Your funds are reserved.",
            "tx_id": str(wd.id),
            "amount": float(amount),
            "fee": float(fee),
            "cash_funded": float(exchange_amt),
        }

    if dest == "external":
        result = usdt_withdraw(req={"amount": float(amount), "to_address": to_address}, db=db, current_user=current_user)
    else:
        result = usdt_internal_payout(req={"amount": float(amount), "recipient": recipient_identifier}, db=db, current_user=current_user)
    result["cash_funded"] = float(exchange_amt)
    return result


@usdt_router.post("/api/wallet/usdt-internal-payout")
def usdt_internal_payout(req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Internal USDT payout: move USDT to another TeloX member's on-chain wallet.
    Fee schedule: 5% to TeloX, 3% to Center Head = 8% total.
    Member must have USDT balance > $100."""
    usdt_maintenance_guard()
    from sqlalchemy import func as sqfunc

    amount = Decimal(str(req.get("amount", 0)))
    recipient_identifier = req.get("recipient", "").strip()  # email, telox_id, username, or USDT wallet address

    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")
    MIN_INTERNAL_PAYOUT_AMOUNT = Decimal("100")
    if amount < MIN_INTERNAL_PAYOUT_AMOUNT:
        raise HTTPException(status_code=400, detail=f"Minimum internal payout amount is {float(MIN_INTERNAL_PAYOUT_AMOUNT)} USDT")

    current_balance = Decimal(str(current_user.crypto_wallet or 0))
    if current_balance < Decimal("100"):
        raise HTTPException(status_code=400, detail="You need at least $100 USDT balance to make internal payouts")

    if not recipient_identifier:
        raise HTTPException(status_code=400, detail="Please specify a recipient (email, TeloX ID, username, or USDT wallet address)")

    # Find recipient member by email, telox_id, username, or on-chain USDT wallet address
    recipient = db.query(models.Member).filter(
        (sqfunc.lower(models.Member.email) == recipient_identifier.lower()) |
        (sqfunc.lower(models.Member.telox_id) == recipient_identifier.lower()) |
        (sqfunc.lower(models.Member.username) == recipient_identifier.lower()) |
        (models.Member.usdt_deposit_address == recipient_identifier) |
        (models.Member.usdt_wallet_address == recipient_identifier)
    ).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient not found. P2P transfers work between TeloX members only (use their email, TeloX ID, username, or USDT wallet address). To send USDT to an external wallet, use the USDT Withdraw option.")
    if recipient.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot send USDT to yourself")
    if not recipient.usdt_deposit_address:
        raise HTTPException(status_code=400, detail="Recipient does not have a USDT wallet yet")

    # Same-network guard: sender and recipient must share at least one active USDT network.
    sender_trc = bool(current_user.usdt_deposit_address and current_user.usdt_wallet_status == "APPROVED")
    sender_bep = bool(current_user.usdt_bep20_deposit_address and current_user.usdt_bep20_wallet_status == "APPROVED")
    recipient_trc = bool(recipient.usdt_deposit_address and recipient.usdt_wallet_status == "APPROVED")
    recipient_bep = bool(recipient.usdt_bep20_deposit_address and recipient.usdt_bep20_wallet_status == "APPROVED")
    shared = (sender_trc and recipient_trc) or (sender_bep and recipient_bep)
    if sender_trc or sender_bep:  # only enforce when sender actually has an active wallet
        if not shared:
            raise HTTPException(
                status_code=400,
                detail="Sender and recipient must share the same USDT network (TRC-20 or BEP-20). This recipient has no wallet on a network you hold."
            )

    # Calculate fees
    telox_fee = (amount * INTERNAL_TELOX_FEE_PCT).quantize(Decimal("0.01"))  # 5%
    center_fee = (amount * INTERNAL_CENTER_HEAD_FEE_PCT).quantize(Decimal("0.01"))  # 3%
    tx_cost_fee = (amount * INTERNAL_TX_COST_PCT).quantize(Decimal("0.01"))  # 2%
    total_fee = telox_fee + center_fee + tx_cost_fee  # 8%
    total_deduction = amount + total_fee

    if total_deduction > current_balance:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient balance. Need: {float(total_deduction)} USDT (amount {float(amount)} + 8% fee {float(total_fee)}), Available: {float(current_balance)} USDT"
        )

    # Deduct from sender
    current_user.crypto_wallet = (current_balance - total_deduction).quantize(Decimal("0.000001"))

    # Credit recipient
    recipient.crypto_wallet = (Decimal(str(recipient.crypto_wallet or 0)) + amount).quantize(Decimal("0.000001"))

    # Credit Center Head fee (3%) if sender has a center
    center_head = None
    if current_user.center:
        center_head = db.query(models.Member).filter(
            sqfunc.lower(models.Member.center) == sqfunc.lower(current_user.center),
            models.Member.is_center_role == True
        ).first()
        if center_head:
            center_head.cash_wallet = (Decimal(str(center_head.cash_wallet or 0)) + center_fee).quantize(Decimal("0.01"))
            # Record center head fee transaction
            db.add(models.Transaction(
                member_id=center_head.id,
                tx_type="USDT_CENTER_FEE",
                amount=float(center_fee),
                description=f"Center Head fee (3%) from internal USDT payout: {current_user.email} → {recipient.email}, Amount: {float(amount)} USDT"
            ))

    # Record USDT transaction for sender
    usdt_tx = models.UsdtTransaction(
        member_id=current_user.id,
        tx_type="internal_payout",
        amount=amount,
        fee=total_fee,
        status="completed",
        to_address=recipient.usdt_deposit_address,
        description=f"Internal payout to {recipient.email}: {float(amount)} USDT (TeloX 5%: ${float(telox_fee)}, Center 3%: ${float(center_fee)})"
    )
    db.add(usdt_tx)

    # Record USDT transaction for recipient (deposit record)
    usdt_tx_recv = models.UsdtTransaction(
        member_id=recipient.id,
        tx_type="internal_receive",
        amount=amount,
        fee=Decimal("0"),
        status="completed",
        from_address=current_user.usdt_deposit_address,
        description=f"Internal receive from {current_user.email}: {float(amount)} USDT"
    )
    db.add(usdt_tx_recv)

    # General transaction ledger for sender
    db.add(models.Transaction(
        member_id=current_user.id,
        tx_type="USDT_INTERNAL_PAYOUT",
        amount=-float(total_deduction),
        description=f"Internal USDT payout: {float(amount)} USDT to {recipient.email}, total fee 8%: ${float(total_fee)}"
    ))

    # General transaction ledger for recipient
    db.add(models.Transaction(
        member_id=recipient.id,
        tx_type="USDT_INTERNAL_RECEIVE",
        amount=float(amount),
        description=f"Internal USDT received from {current_user.email}: {float(amount)} USDT"
    ))

    # Notify sender
    db.add(models.Notification(
        member_id=current_user.id,
        title="Internal USDT Payout Sent",
        content=f"You sent {float(amount)} USDT to {recipient.full_name or recipient.email}. Total fee (8%): ${float(total_fee)}."
    ))

    # Notify recipient
    db.add(models.Notification(
        member_id=recipient.id,
        title="USDT Received",
        content=f"You received {float(amount)} USDT from {current_user.full_name or current_user.email}."
    ))

    # Admin log
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="USDT_INTERNAL_PAYOUT",
        target_id=str(usdt_tx.id),
        action="INTERNAL_PAYOUT",
        new_value=f"From: {current_user.email}, To: {recipient.email}, Amount: {float(amount)}, TeloX Fee: ${float(telox_fee)}, Center Fee: ${float(center_fee)} ({'to ' + center_head.email if center_head else 'no center head'}), TX Cost: ${float(tx_cost_fee)}"
    )
    db.add(admin_log)
    db.commit()

    return {
        "success": True,
        "message": f"Internal payout of {float(amount)} USDT to {recipient.full_name or recipient.email} completed!",
        "amount": float(amount),
        "total_fee": float(total_fee),
        "telox_fee": float(telox_fee),
        "center_fee": float(center_fee),
        "tx_cost_fee": float(tx_cost_fee),
        "recipient_email": recipient.email,
        "recipient_name": recipient.full_name
    }

@usdt_router.post("/api/wallet/deposit-webhook")
def deposit_webhook(req: dict = Body(...), request: Request = None, db: Session = Depends(database.get_db)):
    # ── SECURITY (2026-08-18 theft): this endpoint used to be unauthenticated,
    # letting anyone mint USDT balances for any member (then drain them via
    # withdrawals). The gateway tx-poller already authenticates with
    # X-Internal-Key; require it here and verify the tx on-chain before
    # crediting anything.
    key = (request.headers.get("X-Internal-Key") or "") if request else ""
    expected = os.getenv("WALLET_API_KEY", "")
    if not expected or key != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")
    tx_hash = req.get("tx_hash", "")
    to_address = req.get("to_address", "")
    amount = Decimal(str(req.get("amount", 0)))
    if not tx_hash or not to_address or amount <= 0:
        raise HTTPException(status_code=400, detail="tx_hash, to_address and amount>0 are required")

    member = db.query(models.Member).filter(
        models.Member.usdt_deposit_address == to_address
    ).first()
    if not member:
        return {"success": False, "message": "No member found with this deposit address"}

    existing = db.query(models.UsdtTransaction).filter(
        models.UsdtTransaction.tx_hash == tx_hash,
        models.UsdtTransaction.tx_type == "deposit"
    ).first()
    if existing:
        return {"success": True, "message": "Already processed"}

    # On-chain verification: the tx must appear in the member's TRC-20 incoming
    # feed with a value >= the claimed amount.
    verified = False
    try:
        grid_resp = requests.get(
            f"https://api.trongrid.io/v1/accounts/{to_address}/transactions/trc20?only_confirmed=true&limit=200",
            headers=_trongrid_headers(),
            timeout=12,
        )
        if grid_resp.status_code == 200:
            for t in grid_resp.json().get("data", []):
                if t.get("transaction_id") == tx_hash and t.get("to") == to_address:
                    try:
                        val = Decimal(str(t.get("value", "0"))) / (Decimal("10") ** int(t.get("token_info", {}).get("decimals", 6)))
                        if val >= amount:
                            verified = True
                    except Exception:
                        pass
                    break
    except Exception as exc:
        print(f"[deposit-webhook] verification error: {exc}")
    if not verified:
        return {"success": False, "message": "On-chain verification failed: transaction not found or amount mismatch"}

    member.crypto_wallet = (Decimal(str(member.crypto_wallet or 0)) + amount).quantize(Decimal("0.000001"))

    usdt_tx = models.UsdtTransaction(
        member_id=member.id,
        tx_type="deposit",
        amount=amount,
        fee=Decimal("0"),
        status="completed",
        tx_hash=tx_hash,
        to_address=to_address,
        description=f"USDT deposit: {float(amount)} USDT from {req.get('from_address', 'unknown')}"
    )
    db.add(usdt_tx)

    tx = models.Transaction(
        member_id=member.id,
        tx_type="USDT_DEPOSIT",
        amount=float(amount),
        description=f"USDT deposit confirmed: {float(amount)} USDT (TX: {tx_hash[:16]}...)"
    )
    db.add(tx)

    notification = models.Notification(
        member_id=member.id,
        title="USDT Deposit Received",
        content=f"{float(amount)} USDT has been deposited to your wallet. TX: {tx_hash[:16]}..."
    )
    db.add(notification)
    db.commit()

    # Trigger automatic USDT sweep in a background thread to consolidate funds to Corporate Wallet (index 6)
    if member.usdt_derivation_index is not None:
        def run_sweep():
            try:
                # Give it a 60 second timeout because it may involve sending TRX first, then waiting, then sending USDT
                requests.post(
                    f"{WALLET_API_URL}/wallet/sweep",
                    json={"from_index": member.usdt_derivation_index},
                    timeout=60
                )
            except Exception:
                pass
        threading.Thread(target=run_sweep, daemon=True).start()

    return {"success": True, "message": f"{float(amount)} USDT credited to member {member.email}"}

@usdt_router.get("/api/admin/usdt-withdrawals")
def admin_get_usdt_withdrawals(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    sync_paid_invoices_from_gateway(db)
    withdrawals = db.query(models.UsdtTransaction).filter(
        models.UsdtTransaction.tx_type == "withdrawal"
    ).order_by(models.UsdtTransaction.created_at.desc()).all()
    return [{
        "id": str(w.id),
        "member_id": str(w.member_id),
        "user_email": w.member.email,
        "telox_id": w.member.telox_id,
        "full_name": w.member.full_name,
        "amount": float(w.amount),
        "fee": float(w.fee or 0),
        "gross": float(w.amount + (w.fee or 0)),
        "status": w.status,
        "to_address": w.to_address,
        "tx_hash": w.tx_hash,
        "description": w.description,
        "created_at": w.created_at.isoformat() if w.created_at else None
    } for w in withdrawals]

@usdt_router.get("/api/admin/usdt-transactions")
def admin_get_usdt_transactions(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    # Sync both networks so the admin list is always up to date.
    # These syncs make many external calls (wallet gateway, BscScan, TronGrid)
    # and can take many minutes when the gateway is unreachable — running them
    # inline blocked this endpoint (admin modal hung for 10+ minutes).
    # Run them in a background thread with their own DB session and serve the
    # listing immediately from DB state.
    import threading

    def _admin_usdt_sync_background():
        bg = database.SessionLocal()
        try:
            sync_paid_invoices_from_gateway(bg)
            sync_corporate_outgoing_transfers(bg)
            sync_wallet_issuance_deposits(bg)
            sync_bep20_issuance_deposits(bg)
            sync_bep20_member_deposits(bg)
            sync_bep20_corporate_outgoing(bg)
            sync_bep20_corporate_incoming(bg)
            sync_order_deposits(bg)
            sync_corporate_trx_native(bg)
            sync_corporate_bnb_native(bg)
            bg.commit()
        except Exception as _sync_err:
            try:
                bg.rollback()
            except Exception:
                pass
            print(f"[ADMIN TX SYNC] background sync error: {_sync_err}")
        finally:
            bg.close()

    threading.Thread(target=_admin_usdt_sync_background, daemon=True).start()
    # Operator admin = the default attribution for corporate-receive deposits
    # that have not been assigned to a member/order yet ("pending" list).
    _operator = db.query(models.Member).filter(
        models.Member.is_admin == True
    ).order_by(models.Member.created_at.asc()).first()
    addr_map = {}
    for m in db.query(models.Member).filter(
        (models.Member.usdt_deposit_address != None)
        | (models.Member.usdt_bep20_deposit_address != None)
        | (models.Member.usdt_wallet_address != None)
        | (models.Member.usdt_bep20_wallet_address != None)
    ).all():
        for c in (("usdt_deposit_address", "custodial_trc20"),
                  ("usdt_bep20_deposit_address", "custodial_bep20"),
                  ("usdt_wallet_address", "registered"),
                  ("usdt_bep20_wallet_address", "registered_bep20")):
            addr = getattr(m, c[0], None)
            if addr:
                addr_map.setdefault(str(addr), []).append((m, c[1]))
    txs = db.query(models.UsdtTransaction).order_by(
        models.UsdtTransaction.created_at.desc()
    ).all()
    result = []
    for t in txs:
        is_corp_in = (
            t.tx_type == "external_transfer"
            and t.description
            and "INCOMING" in (t.description or "").upper()
        )
        lookup_addr = t.from_address if (
            t.tx_type in ("deposit", "wallet_issuance_fee", "internal_receive")
            or is_corp_in
        ) else t.to_address
        counterparty = None
        if lookup_addr and lookup_addr in addr_map:
            seen = {}
            for cm, ctype in addr_map[lookup_addr]:
                if cm.id not in seen:
                    seen[cm.id] = {
                        "email": cm.email,
                        "telox_id": cm.telox_id,
                        "full_name": cm.full_name,
                        "wallet_type": ctype,
                    }
            order = {"custodial_trc20": 0, "custodial_bep20": 1,
                     "registered": 2, "registered_bep20": 3}
            counterparty = sorted(
                seen.values(), key=lambda x: order.get(x["wallet_type"], 9)
            )
        result.append({
        "id": str(t.id),
        "member_id": str(t.member_id),
        "user_email": t.member.email if t.member else "Unknown",
        "telox_id": t.member.telox_id if t.member else "N/A",
        "full_name": t.member.full_name if t.member else "Unknown",
        "tx_type": t.tx_type,
        "amount": float(t.amount),
        "fee": float(t.fee or 0),
        "status": t.status,
        "to_address": t.to_address,
        "tx_hash": t.tx_hash,
        "description": t.description,
        "network": (
            "BEP-20" if (t.description or "").find("BEP-20") != -1
            else "TRC-20"
        ),
        "created_at": format_dt(t.created_at),
        "from_address": t.from_address,
        "counterparty": counterparty,
        # Pending = a received deposit not yet assigned to a member (still
        # attributed to the operator admin). Admin steps through these to
        # match them to orders in Order Management.
        "pending": bool(
            t.tx_type == "deposit"
            and t.member_id is not None
            and _operator is not None
            and t.member_id == _operator.id
        ),
        })
    return result

@usdt_router.get("/api/admin/wallet-issuance-requests")
def admin_get_wallet_issuance_requests(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """List wallet issuance requests so Admin can verify the corporate deposit
    (TRC-20 or BEP-20) and complete the wallet issuance process."""
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    sync_wallet_issuance_deposits(db)
    sync_bep20_issuance_deposits(db)
    auto_complete_pending_wallet_issuances(db)
    reqs = db.query(models.WalletIssuanceRequest).order_by(
        models.WalletIssuanceRequest.created_at.desc()
    ).all()
    return [{
        "id": str(r.id),
        "member_id": str(r.member_id),
        "user_email": r.member.email if r.member else "Unknown",
        "telox_id": r.member.telox_id if r.member else "N/A",
        "full_name": r.member.full_name if r.member else "Unknown",
        "status": r.status,
        "network": r.network or "TRC-20",
        "expected_amount": float(r.expected_amount or WALLET_ISSUANCE_TOTAL),
        "credited_amount": float(r.credited_amount or WALLET_ISSUANCE_USDT_CREDIT),
        "fee_amount": float(r.fee_amount or WALLET_ISSUANCE_HOUSE_FEE),
        "gas_amount": float(WALLET_ISSUANCE_GAS_USD),
        "external_from_address": r.external_from_address,
        "deposit_tx_hash": r.deposit_tx_hash,
        "issued_address": r.issued_address,
        "corporate_wallet_address": CORPORATE_BEP20_RECEIVE_ADDRESS if (r.network or "TRC-20") == "BEP-20" else CORPORATE_TRC20_RECEIVE_ADDRESS,
        "explorer_url": (
            f"https://bscscan.com/tx/{r.deposit_tx_hash}" if r.deposit_tx_hash and (r.network or "TRC-20") == "BEP-20"
            else f"https://tronscan.org/#/transaction/{r.deposit_tx_hash}" if r.deposit_tx_hash else None
        ),
        "explorer_label": "Verify on BscScan" if (r.network or "TRC-20") == "BEP-20" else "Verify on TronScan",
        "created_at": format_dt(r.created_at)
    } for r in reqs]

@usdt_router.post("/api/admin/usdt-withdrawals/{tx_id}/process")
def admin_process_usdt_withdrawal(tx_id: UUID, req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    withdrawal = db.query(models.UsdtTransaction).filter(models.UsdtTransaction.id == tx_id).first()
    if not withdrawal:
        raise HTTPException(status_code=404, detail="Withdrawal not found")
    if withdrawal.status != "pending":
        raise HTTPException(status_code=400, detail=f"Withdrawal already {withdrawal.status}")

    action = req.get("action")
    if action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")

    if action == "reject":
        member = withdrawal.member
        total = withdrawal.amount + (withdrawal.fee or 0)
        member.crypto_wallet = (Decimal(str(member.crypto_wallet or 0)) + total).quantize(Decimal("0.000001"))
        withdrawal.status = "rejected"
        admin_log = models.AdminLog(
            admin_id=current_user.id,
            target_type="USDT_WITHDRAWAL",
            target_id=str(withdrawal.id),
            action="REJECTED",
            new_value=f"Withdrawal of {float(withdrawal.amount)} USDT rejected"
        )
        db.add(admin_log)
        notification = models.Notification(
            member_id=withdrawal.member_id,
            title="USDT Withdrawal Rejected",
            content=f"Your withdrawal of {float(withdrawal.amount)} USDT has been rejected."
        )
        db.add(notification)
        db.commit()
        return {"message": "Withdrawal rejected, funds returned"}

    member = withdrawal.member
    network = "BEP-20" if (withdrawal.to_address or "").strip().startswith("0x") else "TRC-20"
    gas_fee = GAS_FEE_TRC20_USDT if network == "TRC-20" else GAS_FEE_BEP20_USDT
    gas_info = member_wallet_gas_info(member, network)

    # Charge the flat gas fee for 2-step routing (crypto first, cash fallback)
    gas_split = {"usdt": Decimal("0"), "cash": Decimal("0")}
    try:
        gas_split = _charge_member_gas_fee(member, gas_fee)
        withdrawal.fee = (withdrawal.fee or 0) + gas_fee
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    manual_override = req.get("manual_override", False)
    if manual_override:
        withdrawal.tx_hash = "manual_override"
    else:
        try:
            step1_hash, step2_hash = two_step_external_withdraw(
                member, network, withdrawal.to_address, withdrawal.amount, gas_info["fund_amount"]
            )
            withdrawal.tx_hash = step2_hash
        except Exception as e:
            _refund_member_gas_fee(member, gas_split)
            withdrawal.fee = (withdrawal.fee or 0) - gas_fee
            raise HTTPException(status_code=502, detail=f"Withdrawal broadcast failed: {e}")

    withdrawal.status = "completed"
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="USDT_WITHDRAWAL",
        target_id=str(withdrawal.id),
        action="APPROVED",
        new_value=f"Withdrawal of {float(withdrawal.amount)} USDT to {withdrawal.to_address} approved (2-step routed, gas fee ${float(gas_fee)})"
    )
    db.add(admin_log)
    notification = models.Notification(
        member_id=withdrawal.member_id,
        title="USDT Withdrawal Approved",
        content=f"Your withdrawal of {float(withdrawal.amount)} USDT to {withdrawal.to_address} has been processed (2-step routed to your wallet then out). TX: {withdrawal.tx_hash}"
    )
    db.add(notification)
    db.commit()

    return {"message": "Withdrawal approved and processed", "tx_hash": withdrawal.tx_hash}

@usdt_router.post("/api/admin/generate-usdt-wallet/{member_id}")
def admin_generate_usdt_wallet(member_id: UUID, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    member = db.query(models.Member).filter(models.Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    issuance = db.query(models.WalletIssuanceRequest).filter(
        models.WalletIssuanceRequest.member_id == member.id,
        models.WalletIssuanceRequest.status.in_(["PENDING_DEPOSIT", "DEPOSIT_RECEIVED"])
    ).first()
    network = (issuance.network if issuance else None) or "TRC-20"

    if network == "BEP-20":
        if member.usdt_bep20_deposit_address:
            raise HTTPException(status_code=400, detail="Member already has a BEP-20 USDT deposit wallet")
        issuance_address_field = "usdt_bep20_deposit_address"
    else:
        if member.usdt_deposit_address:
            raise HTTPException(status_code=400, detail="Member already has a USDT deposit wallet")
        issuance_address_field = "usdt_deposit_address"

    # External-payment issuance: verify the $110 corporate deposit was received before issuing
    if issuance:
        sync_wallet_issuance_deposits(db)
        if network == "BEP-20":
            sync_bep20_issuance_deposits(db)
        db.refresh(issuance)
        if issuance.status != "DEPOSIT_RECEIVED":
            raise HTTPException(
                status_code=400,
                detail=f"Member's ${float(issuance.expected_amount or 110.00):.2f} wallet-issuance deposit from {issuance.external_from_address or 'external wallet'} has not been received/verified yet. The deposit must be confirmed on-chain before issuing the wallet."
            )

    try:
        invoice_id = f"member-{member.id}-bep20" if network == "BEP-20" else f"member-{member.id}"
        result = get_or_create_wallet(invoice_id, network=network)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to generate wallet: {e}")

    if network == "BEP-20":
        member.usdt_bep20_deposit_address = result["address"]
        member.usdt_bep20_wallet_address = result["address"]
        member.usdt_bep20_wallet_status = "APPROVED"
        member.usdt_bep20_derivation_index = result.get("derivation_index")
        member.usdt_wallet_network = "BEP-20"
        issued_address = result["address"]
    else:
        member.usdt_deposit_address = result["address"]
        member.usdt_wallet_address = result["address"]
        member.usdt_wallet_status = "APPROVED"
        member.usdt_derivation_index = result.get("derivation_index")
        member.usdt_wallet_network = "TRC-20"
        issued_address = result["address"]

    # Complete external-payment issuance: member pays cash-first — the cash portion
    # (110 − shortfall) is deducted from Cash Wallet, the shortfall arrived
    # externally as USDT. Then credit the member's internal USDT ledger (+$50
    # crypto_wallet); the $50 gas is funded on-chain below; $10 stays as the
    # house fee. Total member outlay = $110.
    if issuance:
        credit = Decimal(str(issuance.credited_amount or WALLET_ISSUANCE_USDT_CREDIT))
        fee_amt = Decimal(str(issuance.fee_amount or WALLET_ISSUANCE_HOUSE_FEE))
        gas_amt = WALLET_ISSUANCE_GAS_USD
        shortfall = Decimal(str(issuance.expected_amount or WALLET_ISSUANCE_TOTAL))
        cash_portion = (WALLET_ISSUANCE_TOTAL - shortfall).quantize(Decimal("0.000001"))
        cash = Decimal(str(member.cash_wallet or 0))
        if cash < cash_portion:
            raise HTTPException(
                status_code=400,
                detail=f"Member's Cash Wallet balance (${float(cash):.2f}) is below the cash portion of the wallet-issuance payment (${float(cash_portion):.2f})."
            )
        member.cash_wallet = (cash - cash_portion).quantize(Decimal("0.000001"))
        member.crypto_wallet = (Decimal(str(member.crypto_wallet or 0)) + credit).quantize(Decimal("0.000001"))
        issuance.issued_address = result["address"]
        issuance.status = "COMPLETED"
        db.add(models.Transaction(
            member_id=member.id,
            tx_type="WALLET_ISSUANCE",
            amount=-float(cash_portion),
            currency="USD",
            description=f"USDT wallet issuance: ${float(cash_portion):.2f} cash + ${float(shortfall):.2f} external USDT = $110.00; ${float(credit):.2f} internal USDT ledger + ${float(gas_amt):.2f} gas on-chain + ${float(fee_amt):.2f} house fee. TX: {(issuance.deposit_tx_hash or '')[:16]}"
        ))
        db.add(models.Notification(
            member_id=member.id,
            title="USDT Wallet Issued & USDT Credited",
            content=f"Your TeloX USDT ({network}) wallet has been issued. ${float(credit):.2f} was credited to your USDT wallet and ${float(gas_amt):.2f} in {('BNB' if network == 'BEP-20' else 'TRX')} gas was funded on-chain for you to transact. Deposit address: {result['address']}"
        ))
    else:
        db.add(models.Notification(
            member_id=member.id,
            title="USDT Wallet Activated",
            content=f"Your TeloxLife USDT ({network}) wallet has been created. Deposit address: {result['address']}. You can now receive USDT."
        ))

    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(member.id),
        action="GENERATE_USDT_WALLET",
        new_value=f"USDT ({network}) deposit wallet generated: {result['address']}"
    )
    db.add(admin_log)

    db.commit()

    # Gas setup: fund native gas on the new wallet (TRX for TRC-20, BNB for BEP-20)
    # at ~$50 value — covered by the issuance payment, never charged to cash.
    # Runs after issuance so a gas failure never blocks the wallet being issued.
    gas_result = None
    try:
        gas_result = allocate_issuance_gas(member, db, network=network)
    except HTTPException as be:
        gas_result = {"success": False, "error": be.detail}

    return {
        "success": True,
        "network": network,
        "address": result["address"],
        "derivation_index": result.get("derivation_index"),
        "gas_setup": gas_result,
        "message": f"USDT ({network}) wallet generated for {member.email}"
    }

def _derive_private_key_hex(derivation_index: int, network: str = "TRC-20") -> str:
    """Derive via the isolated wallet-gateway. The master mnemonic never
    resides on this internet-facing server; all signing material stays on the
    crypto VM behind X-Internal-Key auth."""
    import requests as _rq
    _key = os.getenv("WALLET_API_KEY", "")
    _r = _rq.post(
        f"{WALLET_API_URL}/wallet/export-priv",
        json={"derivation_index": int(derivation_index), "network": network},
        headers={"X-Internal-Key": _key},
        timeout=15,
    )
    if _r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"gateway derive failed: {_r.text[:120]}")
    return _r.json().get("private_key_hex", "")

@usdt_router.get("/api/wallet/export-private-key")
def export_own_private_key(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Export the private key for the current member's USDT wallet. Admin only."""
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    if current_user.usdt_wallet_network == "BEP-20":
        addr = current_user.usdt_bep20_deposit_address
        index = current_user.usdt_bep20_derivation_index
        status = current_user.usdt_bep20_wallet_status
        network = "BEP-20"
    else:
        addr = current_user.usdt_deposit_address
        index = current_user.usdt_derivation_index
        status = current_user.usdt_wallet_status
        network = "TRC-20"
    if not addr or not index:
        raise HTTPException(status_code=400, detail="You do not have an active USDT wallet")
    if status not in ("ACTIVE", "APPROVED"):
        raise HTTPException(status_code=400, detail=f"Wallet status is {status}, cannot export key")
    try:
        priv_key_hex = _derive_private_key_hex(index, network)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to derive private key: {e}")
    return {
        "success": True,
        "network": network,
        "address": addr,
        "derivation_index": index,
        "private_key_hex": priv_key_hex,
        "warning": "NEVER share this key. Anyone with it can steal your funds."
    }

@usdt_router.get("/api/admin/export-private-key/{member_id}")
def admin_export_private_key(member_id: UUID, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Admin endpoint: export private key for any member's wallet."""
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    member = db.query(models.Member).filter(models.Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    if member.usdt_wallet_network == "BEP-20":
        addr = member.usdt_bep20_deposit_address
        index = member.usdt_bep20_derivation_index
        status = member.usdt_bep20_wallet_status
        network = "BEP-20"
    else:
        addr = member.usdt_deposit_address
        index = member.usdt_derivation_index
        status = member.usdt_wallet_status
        network = "TRC-20"
    if not addr or not index:
        raise HTTPException(status_code=400, detail="Member does not have an active USDT wallet")
    try:
        priv_key_hex = _derive_private_key_hex(index, network)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to derive private key: {e}")
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="USDT_WALLET",
        target_id=str(member.id),
        action="EXPORT_PRIVATE_KEY",
        new_value=f"Private key exported for {network} wallet at {addr}"
    )
    db.add(admin_log)
    db.commit()
    return {
        "success": True,
        "network": network,
        "address": addr,
        "derivation_index": index,
        "private_key_hex": priv_key_hex,
        "warning": "NEVER share this key. Anyone with it can steal your funds."
    }

@usdt_router.post("/api/admin/usdt-withdrawals/{tx_id}/set-hash")
def admin_set_withdrawal_hash(tx_id: UUID, req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    withdrawal = db.query(models.UsdtTransaction).filter(models.UsdtTransaction.id == tx_id).first()
    if not withdrawal:
        raise HTTPException(status_code=404, detail="Withdrawal not found")
    
    new_hash = req.get("tx_hash", "").strip()
    if not new_hash:
        raise HTTPException(status_code=400, detail="Transaction hash is required")
        
    withdrawal.tx_hash = new_hash
    withdrawal.description += f" (Manual Hash Set: {new_hash})"
    db.commit()
    return {"success": True, "message": "Transaction hash updated successfully"}

@usdt_router.get("/api/admin/corporate-wallet-status")
def get_corporate_wallet_status(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Returns corporate wallet status — segregated RECEIVE vs SEND wallets across
    both networks (TRC-20 + BEP-20), balances fetched locally-first, plus cached
    TronGrid gas/energy figures and real-time DB financial totals."""
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    # Read cached TronGrid values (non-blocking; for legacy TRX/energy + old corp)
    with _trongrid_cache_lock:
        cached = dict(_trongrid_cache)

    # Local-first balance fetches (graceful: 0.0 on transient error)
    def _safe_usdt(addr: str, net: str) -> float:
        try:
            if not addr:
                return 0.0
            v = _get_onchain_usdt_balance(addr) if net == "TRC-20" else get_bep20_usdt_balance(addr)
            return float(v or 0.0)
        except Exception as e:
            print(f"[CORP STATUS] balance fetch failed {net} {addr}: {e}")
            return 0.0

    trc20_receive_usdt = _safe_usdt(CORPORATE_TRC20_RECEIVE_ADDRESS, "TRC-20")
    trc20_send_usdt    = _safe_usdt(_NEW_CORP_TRC20, "TRC-20")
    bep20_receive_usdt = _safe_usdt(CORPORATE_BEP20_RECEIVE_ADDRESS, "BEP-20")
    bep20_send_usdt    = _safe_usdt(_NEW_CORP_BEP20, "BEP-20")
    try:
        bep20_bnb_balance = float(get_bnb_balance(_NEW_CORP_BEP20) or 0.0)
    except Exception:
        bep20_bnb_balance = 0.0

    # ── Authoritative corporate balances via the gateway (index 6) — includes
    # ── live native gas (TRX/BNB); falls back to the local probes above. ──
    trc20_receive_trx = 0.0
    bep20_receive_bnb = 0.0
    try:
        _gw_resp = requests.get(
            f"{WALLET_API_URL}/wallet/balance",
            params={
                "derivation_index": CORPORATE_BEP20_WALLET_INDEX,
                "trc20_derivation_index": CORPORATE_BEP20_WALLET_INDEX,
                "bep20_derivation_index": CORPORATE_BEP20_WALLET_INDEX,
            },
            headers={"X-Internal-Key": os.getenv("WALLET_API_KEY", "")},
            timeout=8,
        )
        if _gw_resp.status_code == 200:
            for _n in _gw_resp.json().get("networks", []):
                if _n.get("network") == "trc20":
                    trc20_receive_usdt = float(_n.get("usdt_balance") or trc20_receive_usdt)
                    trc20_receive_trx = float(_n.get("native_balance") or 0.0)
                elif _n.get("network") == "bep20":
                    bep20_receive_usdt = float(_n.get("usdt_balance") or bep20_receive_usdt)
                    bep20_receive_bnb = float(_n.get("native_balance") or 0.0)
    except Exception as exc:
        print(f"[CORP STATUS] gateway balance probe failed: {exc}")

    # ── Secured Trust Wallet monitoring (post-sweep treasury) ──
    secured_wallet_usdt = _safe_usdt(SECURED_SWEEP_DEST, "BEP-20")
    try:
        secured_wallet_bnb = float(get_bnb_balance(SECURED_SWEEP_DEST) or 0.0)
    except Exception:
        secured_wallet_bnb = 0.0

    legacy_corp_bep20_usdt = float(get_bep20_usdt_balance(CORPORATE_BEP20_WALLET_ADDRESS) or 0)

    # Aggregate the card total: dedupe when receive==send after rotation (same index)
    _seen_addrs=set()
    _total_parts=[]
    for _addr,_bal in [(CORPORATE_TRC20_RECEIVE_ADDRESS,trc20_receive_usdt), (_NEW_CORP_TRC20,trc20_send_usdt), (CORPORATE_BEP20_RECEIVE_ADDRESS,bep20_receive_usdt), (_NEW_CORP_BEP20,bep20_send_usdt)]:
        _k=(_addr or "").lower()
        if _k and _k not in _seen_addrs:
            _seen_addrs.add(_k)
            _total_parts.append(_bal)
    corporate_usdt_total = sum(_total_parts)

    # External-only received total (≥$0.49, DB-recorded deposits to corporate)
    _corp_addrs_lower=[a.lower() for a in [CORPORATE_TRC20_RECEIVE_ADDRESS, _NEW_CORP_TRC20, CORPORATE_BEP20_RECEIVE_ADDRESS, CORPORATE_BEP20_WALLET_ADDRESS, _NEW_CORP_BEP20] if a]
    external_usdt_received_total = db.query(func.sum(models.UsdtTransaction.amount)).filter(
        func.lower(models.UsdtTransaction.to_address).in_(_corp_addrs_lower),
        models.UsdtTransaction.tx_type.in_(['deposit','external_transfer','internal_receive']),
        models.UsdtTransaction.status=='completed',
        models.UsdtTransaction.amount >= Decimal('0.49')
    ).scalar() or Decimal('0.00')

    total_member_cash = db.query(func.sum(models.Member.cash_wallet)).scalar() or Decimal('0.00')
    total_member_crypto = db.query(func.sum(models.Member.crypto_wallet)).scalar() or Decimal('0.00')

    payouts_completed = db.query(models.PayoutRequest).filter(models.PayoutRequest.status == 'PAID').all()
    total_payout_fees = Decimal('0.00')
    for p in payouts_completed:
        gross = p.amount / Decimal('0.92')
        total_payout_fees += (gross - p.amount)

    total_withdrawal_fees = db.query(func.sum(models.UsdtTransaction.fee)).filter(
        models.UsdtTransaction.tx_type == 'withdrawal',
        models.UsdtTransaction.status == 'completed'
    ).scalar() or Decimal('0.00')

    return {
        "corporate_usdt_total": corporate_usdt_total,
        "external_usdt_received_total": float(external_usdt_received_total),
        # TRC-20 (RECEIVE = member-deposit / Trust Wallet; SEND = custodial)
        "trc20_receive_usdt": trc20_receive_usdt,
        "trc20_receive_address": CORPORATE_TRC20_RECEIVE_ADDRESS,
        "trc20_send_usdt": trc20_send_usdt,
        "trc20_send_address": _NEW_CORP_TRC20,
        # BEP-20 (RECEIVE = member-deposit; SEND = custodial)
        "bep20_receive_usdt": bep20_receive_usdt,
        "bep20_receive_address": CORPORATE_BEP20_RECEIVE_ADDRESS,
        "bep20_send_usdt": bep20_send_usdt,
        "bep20_send_address": _NEW_CORP_BEP20,
        "bep20_bnb_balance": bep20_bnb_balance,
        # New secured Trust Wallet (post-sweep treasury)
        "secured_wallet_usdt": secured_wallet_usdt,
        "secured_wallet_bnb": secured_wallet_bnb,
        "secured_wallet_address": SECURED_SWEEP_DEST,
        # Live native gas on the operating corporate wallets
        "trc20_receive_trx": trc20_receive_trx,
        "bep20_receive_bnb": bep20_receive_bnb,
        # Per-wallet breakdown for the admin panel table
        "wallets": [
            {"label": "Corporate TRC-20", "network": "TRC-20", "address": CORPORATE_TRC20_RECEIVE_ADDRESS, "usdt": trc20_receive_usdt, "native_symbol": "TRX", "native_balance": trc20_receive_trx, "role": "operating"},
            {"label": "Corporate BEP-20", "network": "BEP-20", "address": CORPORATE_BEP20_RECEIVE_ADDRESS, "usdt": bep20_receive_usdt, "native_symbol": "BNB", "native_balance": bep20_receive_bnb, "role": "operating"},
            {"label": "Secured Trust Wallet", "network": "BEP-20", "address": SECURED_SWEEP_DEST, "usdt": secured_wallet_usdt, "native_symbol": "BNB", "native_balance": secured_wallet_bnb, "role": "secured"},
            {"label": "Legacy TRC-20 (old)", "network": "TRC-20", "address": CORPORATE_WALLET_ADDRESS, "usdt": cached["usdt_balance"], "native_symbol": "TRX", "native_balance": cached["trx_balance"], "role": "legacy"},
            {"label": "Legacy BEP-20 (old)", "network": "BEP-20", "address": CORPORATE_BEP20_WALLET_ADDRESS, "usdt": legacy_corp_bep20_usdt, "native_symbol": "BNB", "native_balance": 0.0, "role": "legacy"},
        ],
        # Legacy/archived old corporate (drained/archived post-incident)
        "legacy_corp_trc20_usdt": cached["usdt_balance"],
        "legacy_corp_trc20_address": CORPORATE_WALLET_ADDRESS,
        "legacy_corp_bep20_usdt": legacy_corp_bep20_usdt,
        "legacy_corp_bep20_address": CORPORATE_BEP20_WALLET_ADDRESS,
        # Gas / energy (TronGrid-cached)
        "usdt_balance": corporate_usdt_total,
        "trx_balance": cached["trx_balance"],
        "staked_energy_trx": cached["staked_energy_trx"],
        "available_energy": cached["available_energy"],
        "energy_limit": cached["energy_limit"],
        "bnb_price": get_bnb_price_usdt(),
        "trx_price": get_trx_price_usdt(),
        "bep20_wallet_address": _NEW_CORP_BEP20,
        "total_member_cash": float(total_member_cash),
        "total_member_crypto": float(total_member_crypto),
        "total_payout_fees": float(total_payout_fees),
        "total_withdrawal_fees": float(total_withdrawal_fees),
        "cache_last_updated": cached["last_updated"],
        "cache_error": cached["error"]
    }

REFUEL_ADMIN_EMAILS = {
    "admin@intellibourne.com",
    "branfordross@gmail.com",
    "usazeus1@gmail.com",
    "admin@teloxlife.com",
}

@usdt_router.post("/api/admin/usdt/refuel-bnb")
def admin_refuel_bnb(req: dict = Body(...), current_user: models.Member = Depends(get_current_member)):
    """Admin: auto-refuel the corporate BSC gas wallet by transferring native BNB
    from a sibling custodial wallet (default: json4rest personal BEP-20 wallet,
    derivation index 108). Reliable where the DEX router swap cannot execute.
    dry_run=true returns a live preview without broadcasting."""
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    target_bnb = float(req.get("target_bnb", 0.05))
    source_index = req.get("source_index")
    dry_run = bool(req.get("dry_run", False))
    if target_bnb <= 0:
        raise HTTPException(status_code=400, detail="target_bnb must be > 0")
    payload = {
        "corporate_index": CORPORATE_BEP20_WALLET_INDEX,
        "target_bnb": target_bnb,
        "source_candidates": [108],
    }
    if source_index is not None:
        payload["source_index"] = int(source_index)
    if dry_run:
        try:
            bal_resp = requests.get(
                f"{WALLET_API_URL}/wallet/balance",
                params={
                    "derivation_index": CORPORATE_BEP20_WALLET_INDEX,
                    "trc20_derivation_index": CORPORATE_BEP20_WALLET_INDEX,
                    "bep20_derivation_index": CORPORATE_BEP20_WALLET_INDEX,
                },
                timeout=20,
            )
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Failed to reach gateway for preview: {e}")
        if bal_resp.status_code != 200:
            raise HTTPException(status_code=502, detail=f"Gateway balance failed: {bal_resp.text[:200]}")
        data = bal_resp.json()
        corp_bnb = next(
            (n.get("native_balance") for n in data.get("networks", []) if n.get("network") == "bep20"),
            0.0,
        )
        return {
            "dry_run": True,
            "target_bnb": target_bnb,
            "corporate_bnb": corp_bnb,
            "shortage": max(0.0, target_bnb - (corp_bnb or 0)),
            "mechanism": "Cross-wallet BNB transfer from sibling custodial index 108",
        }
    try:
        resp = requests.post(
            f"{WALLET_API_URL}/wallet/bep20/refuel",
            json=payload,
            timeout=180,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to reach gateway for refuel: {e}")
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Gateway refuel failed: {resp.text[:300]}")
    return resp.json()

@usdt_router.post("/api/admin/sweep-all")
def admin_sweep_all(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    members = db.query(models.Member).filter(models.Member.usdt_derivation_index != None).all()
    swept_count = 0
    errors = []
    
    for m in members:
        if m.usdt_derivation_index == CORPORATE_WALLET_INDEX:
            continue
        if not m.usdt_deposit_address:
            continue
            
        try:
            from base58 import b58decode_check
            decoded = b58decode_check(m.usdt_deposit_address)
            hex_addr = decoded.hex()[2:]
            parameter = hex_addr.rjust(64, '0')
            resp = requests.post(
                'https://api.trongrid.io/wallet/triggerconstantcontract',
                json={
                    'contract_address': '41a614f803b6fd780986a42c78ec9c7f77e6ded13c',
                    'function_selector': 'balanceOf(address)',
                    'parameter': parameter,
                    'owner_address': '41a614f803b6fd780986a42c78ec9c7f77e6ded13c'
                },
                timeout=5
            )
            if resp.status_code == 200:
                resJson = resp.json()
                if 'constant_result' in resJson and len(resJson['constant_result']) > 0:
                    hexVal = resJson['constant_result'][0]
                    bal = int(hexVal, 16) / 1_000_000
                    if bal > 0.01:
                        sweep_resp = requests.post(
                            f"{WALLET_API_URL}/wallet/sweep",
                            json={"from_index": m.usdt_derivation_index},
                            timeout=60
                        )
                        if sweep_resp.status_code == 200:
                            swept_count += 1
                        else:
                            detail = sweep_resp.json().get('detail', 'Unknown error')
                            errors.append(f"Index {m.usdt_derivation_index} ({m.email}): {detail}")
        except Exception as e:
            errors.append(f"Index {m.usdt_derivation_index} ({m.email}): {str(e)}")
            
    return {
        "success": True,
        "swept_count": swept_count,
        "errors": errors
    }
