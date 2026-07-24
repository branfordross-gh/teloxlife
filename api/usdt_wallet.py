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
        "internal_fee_pct": float(INTERNAL_TOTAL_FEE_PCT * 100),  # 10%
        "internal_telox_pct": float(INTERNAL_TELOX_FEE_PCT * 100),  # 5%
        "internal_center_pct": float(INTERNAL_CENTER_HEAD_FEE_PCT * 100),  # 3%
        "internal_tx_pct": float(INTERNAL_TX_COST_PCT * 100)  # 2%
    }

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

                    # Fetch actual value transferred to this address from TronGrid to support overpayments
                    actual_amount = Decimal(str(inv.get("amount", 0)))
                    try:
                        grid_resp = requests.get(
                            f"https://api.trongrid.io/v1/accounts/{to_address}/transactions/trc20",
                            timeout=8
                        )
                        if grid_resp.status_code == 200:
                            grid_data = grid_resp.json()
                            for tx in grid_data.get("data", []):
                                if tx.get("transaction_id") == tx_hash:
                                    val_str = tx.get("value", "0")
                                    decimals = int(tx.get("token_info", {}).get("decimals", 6))
                                    actual_amount = Decimal(val_str) / (Decimal("10") ** decimals)
                                    break
                    except Exception as e:
                        print(f"Error fetching actual amount from TronGrid: {e}")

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

# ── Background scheduler: runs sync every 2 minutes for 24/7 deposit detection ──
_sync_thread_started = False

def _background_sync_loop():
    """Background thread that syncs deposits from TronGrid every 2 minutes."""
    while True:
        try:
            time.sleep(120)  # Wait 2 minutes between syncs
            db = next(database.get_db())
            try:
                sync_paid_invoices_from_gateway(db)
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
    and stores results in _trongrid_cache. Runs in a background thread."""
    usdt_balance = Decimal("0.00")
    trx_balance = Decimal("0.00")
    staked_energy_trx = Decimal("0.00")
    available_energy = 0
    energy_limit_val = 0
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
    print(f"[TronGrid Cache] Refreshed: USDT={float(usdt_balance)}, TRX={float(trx_balance)}, Energy={available_energy}/{energy_limit_val}")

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
    return {
        "deposit_address": current_user.usdt_deposit_address,
        "derivation_index": current_user.usdt_derivation_index,
        "wallet_status": current_user.usdt_wallet_status or "none",
        "balance": float(current_user.crypto_wallet or 0),
        "usdt_wallet_address": current_user.usdt_wallet_address,
        "transactions": [{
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
    }

@usdt_router.post("/api/wallet/usdt-withdraw")
def usdt_withdraw(req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """External withdrawal: send USDT to member's designated external wallet.
    Fee: $5 first time, $3 subsequent (flat fee).
    Minimum USDT balance: $100."""
    amount = Decimal(str(req.get("amount", 0)))
    to_address = req.get("to_address", "").strip()

    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")
    if amount < MIN_EXTERNAL_WITHDRAWAL_AMOUNT:
        raise HTTPException(status_code=400, detail=f"Minimum withdrawal amount is {float(MIN_EXTERNAL_WITHDRAWAL_AMOUNT)} USDT")
    if not to_address or len(to_address) != 34 or to_address[0] != "T":
        raise HTTPException(status_code=400, detail="Invalid TRC-20 address")

    fee = get_external_withdrawal_fee(db, current_user.id)
    total_deduction = amount + fee

    current_balance = Decimal(str(current_user.crypto_wallet or 0))
    if total_deduction > current_balance:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient balance. Required: {float(total_deduction)} USDT (amount {float(amount)} + fee {float(fee)}), Available: {float(current_balance)} USDT"
        )

    current_user.crypto_wallet = (current_balance - total_deduction).quantize(Decimal("0.000001"))

    usdt_tx = models.UsdtTransaction(
        member_id=current_user.id,
        tx_type="withdrawal",
        amount=amount,
        fee=fee,
        status="completed",
        to_address=to_address,
        description=f"External withdrawal: {float(amount)} USDT to {to_address} (flat fee: ${float(fee)})"
    )
    db.add(usdt_tx)

    tx = models.Transaction(
        member_id=current_user.id,
        tx_type="USDT_WITHDRAWAL",
        amount=-float(total_deduction),
        description=f"External USDT withdrawal: {float(amount)} USDT to {to_address}, fee ${float(fee)}"
    )
    db.add(tx)

    notification = models.Notification(
        member_id=current_user.id,
        title="USDT Withdrawal Processed",
        content=f"Your withdrawal of {float(amount)} USDT to {to_address} has been processed. Fee: ${float(fee)}."
    )
    db.add(notification)

    # Broadcast via gateway
    tx_hash = "manual"
    broadcast_success = False
    broadcast_error = ""
    try:
        resp = requests.post(
            f"{WALLET_API_URL}/wallet/withdraw",
            json={
                "from_index": CORPORATE_WALLET_INDEX,
                "to_address": to_address,
                "amount": float(amount)
            },
            timeout=30
        )
        if resp.status_code == 200:
            result = resp.json()
            tx_hash = result.get("tx_hash", "manual")
            broadcast_success = True
        else:
            broadcast_error = f"Gateway returned {resp.status_code}: {resp.text}"
    except Exception as e:
        broadcast_error = str(e)

    if not broadcast_success:
        current_user.crypto_wallet = (Decimal(str(current_user.crypto_wallet or 0)) + total_deduction).quantize(Decimal("0.000001"))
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
        new_value=f"Amount: {float(amount)}, Fee: ${float(fee)}, To: {to_address}, Success: {broadcast_success}, Hash: {usdt_tx.tx_hash}"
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
        "message": f"Withdrawal processed successfully! Fee: ${float(fee)} USDT",
        "tx_id": str(usdt_tx.id),
        "amount": float(amount),
        "fee": float(fee),
        "tx_hash": usdt_tx.tx_hash
    }


@usdt_router.post("/api/wallet/usdt-internal-payout")
def usdt_internal_payout(req: dict = Body(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Internal USDT payout: move USDT to another TeloX member's on-chain wallet.
    Fee schedule: 5% to TeloX, 3% to Center Head, 2% for USDT transaction costs = 10% total.
    Member must have USDT balance > $100."""
    from sqlalchemy import func as sqfunc

    amount = Decimal(str(req.get("amount", 0)))
    recipient_identifier = req.get("recipient", "").strip()  # email, telox_id, or username

    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")

    current_balance = Decimal(str(current_user.crypto_wallet or 0))
    if current_balance < Decimal("100"):
        raise HTTPException(status_code=400, detail="You need at least $100 USDT balance to make internal payouts")

    if not recipient_identifier:
        raise HTTPException(status_code=400, detail="Please specify a recipient (email, TeloX ID, or username)")

    # Find recipient member
    recipient = db.query(models.Member).filter(
        (sqfunc.lower(models.Member.email) == recipient_identifier.lower()) |
        (sqfunc.lower(models.Member.telox_id) == recipient_identifier.lower()) |
        (sqfunc.lower(models.Member.username) == recipient_identifier.lower())
    ).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient member not found")
    if recipient.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot send USDT to yourself")
    if not recipient.usdt_deposit_address:
        raise HTTPException(status_code=400, detail="Recipient does not have a USDT wallet yet")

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
        content=f"You sent {float(amount)} USDT to {recipient.full_name or recipient.email}. Total fee (10%): ${float(total_fee)}."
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
    sync_paid_invoices_from_gateway(db)
    txs = db.query(models.UsdtTransaction).order_by(
        models.UsdtTransaction.created_at.desc()
    ).all()
    return [{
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
        "created_at": format_dt(t.created_at)
    } for t in txs]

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
    manual_override = req.get("manual_override", False)
    if manual_override:
        withdrawal.tx_hash = "manual_override"
    else:
        try:
            # Route withdrawal from Corporate Wallet (index 6 = TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu)
            resp = requests.post(
                f"{WALLET_API_URL}/wallet/withdraw",
                json={
                    "from_index": CORPORATE_WALLET_INDEX,
                    "to_address": withdrawal.to_address,
                    "amount": float(withdrawal.amount)
                },
                timeout=30
            )
            if resp.status_code != 200:
                raise ValueError(f"Wallet API error: {resp.text}")
            result = resp.json()
            withdrawal.tx_hash = result.get("tx_hash")
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Withdrawal broadcast failed: {e}")

    withdrawal.status = "completed"
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="USDT_WITHDRAWAL",
        target_id=str(withdrawal.id),
        action="APPROVED",
        new_value=f"Withdrawal of {float(withdrawal.amount)} USDT to {withdrawal.to_address} approved"
    )
    db.add(admin_log)
    notification = models.Notification(
        member_id=withdrawal.member_id,
        title="USDT Withdrawal Approved",
        content=f"Your withdrawal of {float(withdrawal.amount)} USDT to {withdrawal.to_address} has been processed. TX: {withdrawal.tx_hash}"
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
    if member.usdt_deposit_address:
        raise HTTPException(status_code=400, detail="Member already has a USDT deposit wallet")

    try:
        resp = requests.post(
            f"{WALLET_API_URL}/wallet/generate",
            json={"amount": 1.0, "invoice_id": f"member-{member.id}"},
            timeout=15
        )
        if resp.status_code != 201:
            raise ValueError(f"Wallet API error: {resp.text}")
        result = resp.json()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to generate wallet: {e}")

    member.usdt_deposit_address = result["address"]
    member.usdt_wallet_address = result["address"]
    member.usdt_wallet_status = "APPROVED"
    member.usdt_derivation_index = result.get("derivation_index")

    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(member.id),
        action="GENERATE_USDT_WALLET",
        new_value=f"USDT deposit wallet generated: {result['address']}"
    )
    db.add(admin_log)

    notification = models.Notification(
        member_id=member.id,
        title="USDT Wallet Activated",
        content=f"Your TeloxLife USDT wallet has been created. Deposit address: {result['address']}. You can now receive USDT."
    )
    db.add(notification)
    db.commit()

    return {
        "success": True,
        "address": result["address"],
        "derivation_index": result.get("derivation_index"),
        "message": f"USDT wallet generated for {member.email}"
    }

def _derive_private_key_hex(derivation_index: int) -> str:
    """Derive TRON private key hex from MASTER_MNEMONIC + BIP44 derivation index."""
    mnemonic = os.getenv("MASTER_MNEMONIC")
    if not mnemonic:
        raise HTTPException(status_code=500, detail="MASTER_MNEMONIC not configured on server")
    from bip_utils import Bip39SeedGenerator, Bip44, Bip44Coins, Bip44Changes
    seed = Bip39SeedGenerator(mnemonic).Generate()
    bip44_mst = Bip44.FromSeed(seed, Bip44Coins.TRON)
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
    if not current_user.usdt_deposit_address or not current_user.usdt_derivation_index:
        raise HTTPException(status_code=400, detail="You do not have an active USDT wallet")
    if current_user.usdt_wallet_status not in ("ACTIVE", "APPROVED"):
        raise HTTPException(status_code=400, detail=f"Wallet status is {current_user.usdt_wallet_status}, cannot export key")
    try:
        priv_key_hex = _derive_private_key_hex(current_user.usdt_derivation_index)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to derive private key: {e}")
    return {
        "success": True,
        "address": current_user.usdt_deposit_address,
        "derivation_index": current_user.usdt_derivation_index,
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
    if not member.usdt_deposit_address or not member.usdt_derivation_index:
        raise HTTPException(status_code=400, detail="Member does not have an active USDT wallet")
    try:
        priv_key_hex = _derive_private_key_hex(member.usdt_derivation_index)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to derive private key: {e}")
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="USDT_WALLET",
        target_id=str(member.id),
        action="EXPORT_PRIVATE_KEY",
        new_value=f"Private key exported for wallet at {member.usdt_deposit_address}"
    )
    db.add(admin_log)
    db.commit()
    return {
        "success": True,
        "address": member.usdt_deposit_address,
        "derivation_index": member.usdt_derivation_index,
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
        "total_member_cash": float(total_member_cash),
        "total_member_crypto": float(total_member_crypto),
        "total_payout_fees": float(total_payout_fees),
        "total_withdrawal_fees": float(total_withdrawal_fees),
        "cache_last_updated": cached["last_updated"],
        "cache_error": cached["error"]
    }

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
