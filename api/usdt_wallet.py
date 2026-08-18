import uuid
import os
import requests
import threading
import time
import hashlib
from decimal import Decimal
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Body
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

# Internal on-chain payout (inside TeloX) fee structure
INTERNAL_TELOX_FEE_PCT = Decimal("0.05")       # 5% to TeloX
INTERNAL_CENTER_HEAD_FEE_PCT = Decimal("0.03")  # 3% to Center Head
INTERNAL_TX_COST_PCT = Decimal("0.00")          # 0% (unpublished 2% fee removed)
INTERNAL_TOTAL_FEE_PCT = INTERNAL_TELOX_FEE_PCT + INTERNAL_CENTER_HEAD_FEE_PCT + INTERNAL_TX_COST_PCT  # 8% total

# Auto-issue wallet minimum cash balance requirement
MIN_CASH_WALLET_FOR_USDT_WALLET = Decimal("500.00")

# BEP-20 BNB gas setup: charged at wallet issuance when cash balance allows.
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
            # Skip corporate wallet address to avoid rate limit / transaction pollution
            if m.usdt_deposit_address == CORPORATE_WALLET_ADDRESS or m.usdt_derivation_index == CORPORATE_WALLET_INDEX:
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

                        # Skip corporate-wallet payouts (payouts already recorded as payout transactions)
                        if tx.get("from", "") == CORPORATE_WALLET_ADDRESS:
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
        resp = requests.get(
            f"https://api.trongrid.io/v1/accounts/{CORPORATE_WALLET_ADDRESS}/transactions/trc20"
            f"?only_confirmed=true&limit=200",
            timeout=12,
        )
        if resp.status_code == 429:
            _time.sleep(3)
            resp = requests.get(
                f"https://api.trongrid.io/v1/accounts/{CORPORATE_WALLET_ADDRESS}/transactions/trc20"
                f"?only_confirmed=true&limit=200",
                timeout=12,
            )
        if resp.status_code != 200:
            print(
                f"sync_corporate_outgoing_transfers: TronGrid HTTP {resp.status_code}"
            )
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
        for tx in resp.json().get("data", []):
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
    issuance requests. A member who cannot meet the $100 cash requirement sends
    $110 USDT from their external wallet to the corporate wallet; the scan matches
    on the external source address, marks the request DEPOSIT_RECEIVED and records
    the deposit in the admin USDT activity feed. Throttled to once per minute."""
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
        resp = requests.get(
            f"https://api.trongrid.io/v1/accounts/{CORPORATE_WALLET_ADDRESS}/transactions/trc20"
            f"?only_confirmed=true&limit=200&to_address={CORPORATE_WALLET_ADDRESS}",
            timeout=12
        )
        if resp.status_code == 429:
            _time.sleep(3)
            resp = requests.get(
                f"https://api.trongrid.io/v1/accounts/{CORPORATE_WALLET_ADDRESS}/transactions/trc20"
                f"?only_confirmed=true&limit=200&to_address={CORPORATE_WALLET_ADDRESS}",
                timeout=12
            )
        if resp.status_code != 200:
            print(f"sync_wallet_issuance_deposits: TronGrid HTTP {resp.status_code}")
            return
        used_hashes = set()
        for h in db.query(models.UsdtTransaction.tx_hash).filter(models.UsdtTransaction.tx_hash != None).all():
            h16 = (h[0] or "")[:16]
            if h16:
                used_hashes.add(h16)
        matched = 0
        for tx in resp.json().get("data", []):
            token_info = tx.get("token_info", {})
            if token_info.get("symbol", "").upper() != "USDT":
                continue
            tx_hash = tx.get("transaction_id")
            to_addr = tx.get("to", "")
            from_addr = tx.get("from", "")
            if not tx_hash or to_addr != CORPORATE_WALLET_ADDRESS or from_addr == CORPORATE_WALLET_ADDRESS:
                continue
            if tx_hash[:16] in used_hashes:
                continue
            val_str = tx.get("value", "0")
            decimals = int(token_info.get("decimals", 6))
            try:
                amount = Decimal(val_str) / (Decimal("10") ** decimals)
            except Exception:
                continue
            if amount < CORPORATE_WALLET_ISSUANCE_FEE:
                continue
            for req in pending:
                if req.status == "COMPLETED" or not req.external_from_address:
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
                        to_address=CORPORATE_WALLET_ADDRESS,
                        from_address=from_addr,
                        description=f"[WALLET ISSUANCE] {float(amount):.2f} USDT received from external wallet for wallet issuance. $100 credited on approval + $10 corporate setup fee."
                    ))
                    db.add(models.Transaction(
                        member_id=req.member_id,
                        tx_type="USDT_DEPOSIT",
                        amount=float(amount),
                        description=f"USDT wallet issuance payment received from external wallet ({from_addr}). TX: {tx_hash[:16]}..."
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
    """Issue one pending issuance request by deducting the wallet setup fee from the
    member's Cash Wallet. Returns True if issued, False if not yet eligible."""
    member = req.member
    if not member:
        return False
    network = req.network or "TRC-20"
    required = Decimal(str(req.expected_amount or 110.00))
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

    fee_amt = Decimal(str(req.fee_amount or 10.00))
    db.add(models.Transaction(
        member_id=member.id,
        tx_type="WALLET_ISSUANCE",
        amount=-float(required),
        currency="USD",
        description=f"USDT ({network}) wallet auto-issued & funded from Cash Wallet: ${float(required):.2f} wallet setup deducted (${float(fee_amt):.2f} corporate setup fee). Address: {result['address']}"
    ))
    db.add(models.Notification(
        member_id=member.id,
        title="USDT Wallet Issued (Paid from Cash Wallet)",
        content=f"Your USDT ({network}) wallet has been issued automatically. ${float(required):.2f} was deducted from your Cash Wallet as the wallet setup fee. Deposit address: {result['address']}"
    ))
    db.add(models.AdminLog(
        admin_id=member.id,
        target_type="MEMBER",
        target_id=str(member.id),
        action="AUTO_ISSUE_USDT_WALLET",
        new_value=f"USDT ({network}) wallet auto-issued from Cash Wallet (${float(required):.2f} setup deducted): {result['address']}"
    ))
    db.commit()
    print(f"_auto_issue_wallet_from_cash: issued {network} wallet for {member.email} (${float(required):.2f} from Cash)")
    return True


# ── BEP-20 (BSC) helpers & sync ──

def _bsc_rpc(method: str, params: list) -> dict:
    """Call a BSC JSON-RPC method against a public node. Raises on transport/JSON-RPC error."""
    resp = requests.post(
        BSC_RPC_URL,
        json={"jsonrpc": "2.0", "method": method, "params": params, "id": 1},
        headers={"Content-Type": "application/json"},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise ValueError(f"BSC RPC {method} error: {data['error']}")
    return data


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
        transfers = _fetch_bep20_transfers_to(CORPORATE_BEP20_WALLET_ADDRESS, from_block)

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
            if from_addr.lower() == CORPORATE_BEP20_WALLET_ADDRESS.lower():
                continue
            if amount < CORPORATE_WALLET_ISSUANCE_FEE:
                continue
            for req in pending:
                if req.status == "COMPLETED" or not req.external_from_address:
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
                        to_address=CORPORATE_BEP20_WALLET_ADDRESS,
                        from_address=from_addr,
                        description=f"[WALLET ISSUANCE BEP-20] {float(amount):.2f} USDT received from external wallet for wallet issuance. $100 credited on approval + $10 corporate setup fee."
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
                if from_addr.lower() == CORPORATE_BEP20_WALLET_ADDRESS.lower():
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
                # Auto-issue wallets from Cash when the setup fee can be covered
                auto_complete_pending_wallet_issuances(db)
                # Auto-sweep member wallets holding >= $500 (throttled to every 30 min)
                now = time.time()
                if not _auto_sweep_last_run or (now - _auto_sweep_last_run) >= AUTO_SWEEP_INTERVAL_SEC:
                    _auto_sweep_last_run = now
                    auto_sweep_large_wallets(db)
                if not _bep20_sweep_last_run or (now - _bep20_sweep_last_run) >= AUTO_SWEEP_INTERVAL_SEC:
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
        resp = requests.get('https://api.trongrid.io/v1/accounts/TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu', timeout=10)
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
    """Background thread that refreshes TronGrid balances every 30 seconds."""
    # Immediate first fetch on startup
    _refresh_trongrid_cache()
    while True:
        try:
            time.sleep(30)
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
    print("✅ TronGrid balance cache started (refreshes every 30s)")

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
        try:
            resp = requests.get(
                "https://api.bscscan.com/api",
                params={"module": "account", "action": "tokentx",
                        "contractaddress": BEP20_USDT_CONTRACT, "address": addr,
                        "sort": "desc", "offset": "100", "page": "1"},
                timeout=15,
            )
            rows = (resp.json() or {}).get("result") or []
            out = []
            for r in rows:
                if direction == "in" and str(r.get("to", "")).lower() != addr.lower():
                    continue
                if direction == "out" and str(r.get("from", "")).lower() != addr.lower():
                    continue
                try:
                    amt = float(r.get("value") or 0) / (10 ** int(r.get("tokenDecimal") or 18))
                except Exception:
                    continue
                ts = 0
                try:
                    ts = int(r.get("timeStamp") or 0)
                except Exception:
                    ts = 0
                out.append({
                    "tx_hash": r.get("hash"),
                    "from": r.get("from"),
                    "to": r.get("to"),
                    "amount": amt,
                    "created_at": format_dt(datetime.fromtimestamp(ts, tz=timezone.utc)),
                })
            return out
        except Exception:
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

    return {
        "deposit_address": current_user.usdt_deposit_address,
        "derivation_index": current_user.usdt_derivation_index,
        "wallet_status": current_user.usdt_wallet_status or "none",
        "wallet_network": current_user.usdt_wallet_network or "TRC-20",
        "balance": float(current_user.crypto_wallet or 0),
        "total_balance": total,
        "trc20_balance": trc_balance,
        "bep20_balance": bep_balance,
        "usdt_wallet_address": current_user.usdt_wallet_address,
        "bep20_deposit_address": current_user.usdt_bep20_deposit_address,
        "bep20_derivation_index": current_user.usdt_bep20_derivation_index,
        "bep20_wallet_status": current_user.usdt_bep20_wallet_status or "none",
        "bep20_wallet_address": current_user.usdt_bep20_wallet_address,
        "transactions": merged
    }

@usdt_router.post("/api/wallet/usdt-withdraw")
def usdt_withdraw(req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """External withdrawal: send USDT to member's designated external wallet.
    Supports TRC-20 (Tron, T-address) and BEP-20 (BSC, 0x address) destinations.
    Fee: $5 first time, $3 subsequent (flat fee). Minimum USDT balance: $100."""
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


@usdt_router.post("/api/wallet/usdt-internal-payout")
def usdt_internal_payout(req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Internal USDT payout: move USDT to another TeloX member's on-chain wallet.
    Fee schedule: 5% to TeloX, 3% to Center Head = 8% total.
    Member must have USDT balance > $100."""
    from sqlalchemy import func as sqfunc

    amount = Decimal(str(req.get("amount", 0)))
    recipient_identifier = req.get("recipient", "").strip()  # email, telox_id, username, or USDT wallet address

    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")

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
def deposit_webhook(req: dict = Body(...), db: Session = Depends(database.get_db)):
    tx_hash = req.get("tx_hash", "")
    to_address = req.get("to_address", "")
    amount = Decimal(str(req.get("amount", 0)))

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
    # Sync both networks so the admin list is always up to date
    sync_paid_invoices_from_gateway(db)
    sync_corporate_outgoing_transfers(db)
    sync_wallet_issuance_deposits(db)
    sync_bep20_issuance_deposits(db)
    sync_bep20_member_deposits(db)
    sync_bep20_corporate_outgoing(db)
    sync_bep20_corporate_incoming(db)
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
        "expected_amount": float(r.expected_amount or 110.00),
        "credited_amount": float(r.credited_amount or 100.00),
        "fee_amount": float(r.fee_amount or 10.00),
        "external_from_address": r.external_from_address,
        "deposit_tx_hash": r.deposit_tx_hash,
        "issued_address": r.issued_address,
        "corporate_wallet_address": CORPORATE_BEP20_WALLET_ADDRESS if (r.network or "TRC-20") == "BEP-20" else CORPORATE_WALLET_ADDRESS,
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

    # Complete external-payment issuance: credit $100 to the member's CASH wallet
    # ($10 stays in the corporate wallet as the setup fee; the USDT remains on
    # the corporate wallet — only a cash-wallet credit is given to the member).
    if issuance:
        credit = Decimal(str(issuance.credited_amount or 100.00))
        fee_amt = Decimal(str(issuance.fee_amount or 10.00))
        member.cash_wallet = (Decimal(str(member.cash_wallet or 0)) + credit).quantize(Decimal("0.000001"))
        issuance.issued_address = result["address"]
        issuance.status = "COMPLETED"
        db.add(models.Transaction(
            member_id=member.id,
            tx_type="MANUAL_ADJUSTMENT",
            amount=float(credit),
            currency="USD",
            description=f"USDT wallet issuance cash credit: ${float(credit):.2f} credited to Cash Wallet from $110.00 external payment (${float(fee_amt):.2f} corporate setup fee). TX: {(issuance.deposit_tx_hash or '')[:16]}"
        ))
        db.add(models.Notification(
            member_id=member.id,
            title="USDT Wallet Issued & Cash Credited",
            content=f"Your TeloX USDT ({network}) wallet has been issued. ${float(credit):.2f} has been credited to your Cash Wallet from your ${float(issuance.expected_amount or 110.00):.2f} payment (${float(fee_amt):.2f} corporate setup fee). Deposit address: {result['address']}"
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

    # BEP-20 BNB gas setup: deduct $50 from cash ($5 processing fee + $45 BNB)
    # sent to the new wallet. Runs after issuance so a BNB failure never blocks
    # the wallet being issued.
    bnb_result = None
    if network == "BEP-20":
        try:
            bnb_result = allocate_bep20_bnb(member, db)
        except HTTPException as be:
            bnb_result = {"success": False, "error": be.detail}

    return {
        "success": True,
        "network": network,
        "address": result["address"],
        "derivation_index": result.get("derivation_index"),
        "bnb_setup": bnb_result,
        "message": f"USDT ({network}) wallet generated for {member.email}"
    }

def _derive_private_key_hex(derivation_index: int, network: str = "TRC-20") -> str:
    """Derive private key hex from MASTER_MNEMONIC + BIP44 derivation index.
    network 'TRC-20' uses Tron (coin 195); 'BEP-20' uses BSC/Ethereum (coin 60)."""
    mnemonic = os.getenv("MASTER_MNEMONIC")
    if not mnemonic:
        raise HTTPException(status_code=500, detail="MASTER_MNEMONIC not configured on server")
    from bip_utils import Bip39SeedGenerator, Bip44, Bip44Coins, Bip44Changes
    seed = Bip39SeedGenerator(mnemonic).Generate()
    coin = Bip44Coins.BINANCE_SMART_CHAIN if network == "BEP-20" else Bip44Coins.TRON
    bip44_mst = Bip44.FromSeed(seed, coin)
    key = (bip44_mst
           .Purpose()
           .Coin()
           .Account(0)
           .Change(Bip44Changes.CHAIN_EXT)
           .AddressIndex(derivation_index))
    return key.PrivateKey().Raw().ToHex()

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
    """Returns corporate wallet status using cached TronGrid values (instant response)
    plus real-time DB financial totals. TronGrid data refreshes every 30s in background."""
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    # Read cached TronGrid values (non-blocking)
    with _trongrid_cache_lock:
        cached = dict(_trongrid_cache)

    # Calculate database financial totals (fast DB queries)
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
        "usdt_balance": cached["usdt_balance"],
        "trx_balance": cached["trx_balance"],
        "staked_energy_trx": cached["staked_energy_trx"],
        "available_energy": cached["available_energy"],
        "energy_limit": cached["energy_limit"],
        "bep20_usdt_balance": float(get_bep20_usdt_balance(CORPORATE_BEP20_WALLET_ADDRESS) or 0),
        "bep20_bnb_balance": float(get_bnb_balance(CORPORATE_BEP20_WALLET_ADDRESS) or 0),
        "bnb_price": get_bnb_price_usdt(),
        "trx_price": get_trx_price_usdt(),
        "bep20_wallet_address": CORPORATE_BEP20_WALLET_ADDRESS,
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
    if current_user.email not in REFUEL_ADMIN_EMAILS:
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
    if current_user.email not in ["admin@intellibourne.com", "branfordross@gmail.com", "usazeus1@gmail.com", "admin@teloxlife.com"]:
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
