#!/usr/bin/env python3
import os
import sys

# Add current directory to path so core can be found
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from core.wallet_engine import WalletEngine, TRONAddressHelper
except ImportError as e:
    print(f"ERROR: Could not import WalletEngine: {e}")
    sys.exit(1)

def load_env():
    env_data = {}
    env_paths = [".env", "../.env", "/var/www/crypto/.env", "/app/.env"]
    for path in env_paths:
        if os.path.exists(path):
            with open(path, "r") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        env_data[k.strip()] = v.strip().strip('"').strip("'")
            print(f"Loaded config from {path}")
            break
    return {**env_data, **os.environ}

def main():
    env = load_env()
    mnemonic = env.get("MASTER_MNEMONIC")
    if not mnemonic:
        print("ERROR: MASTER_MNEMONIC not found in environment variables.")
        sys.exit(1)

    # Initialize WalletEngine
    engine = WalletEngine(mnemonic=mnemonic)

    # Override the sign transaction method to use coincurve
    # This fixes the 'ecdsa' signature index out of range bug
    def custom_sign_transaction(raw_transaction: dict, private_key_bytes: bytes) -> dict:
        import hashlib
        import coincurve
        
        raw_data_hex = raw_transaction.get("raw_data_hex")
        if not raw_data_hex:
            raise ValueError("Missing raw_data_hex in transaction")

        raw_data_bytes = bytes.fromhex(raw_data_hex)
        msg_hash = hashlib.sha256(raw_data_bytes).digest()

        private_key = coincurve.PrivateKey(private_key_bytes)
        signature = private_key.sign_recoverable(msg_hash, hasher=None)

        r_s = signature[:64]
        v = signature[64]
        if v < 27:
            v += 27

        signature_hex = r_s.hex() + hex(v)[2:].zfill(2)

        signed_transaction = dict(raw_transaction)
        signed_transaction["signature"] = [signature_hex]

        return signed_transaction

    engine._sign_transaction = custom_sign_transaction

    # Target index for Branch Head (usazeus1)
    target_index = 6
    address = engine.derive_address(target_index)
    priv_key_bytes = engine.derive_private_key_bytes(target_index)

    print(f"Derived Address: {address}")
    expected_address = "TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu"
    if address != expected_address:
        print(f"WARNING: Derived address {address} does not match expected corporate wallet {expected_address}!")
        sys.exit(1)

    # Get TRX balance
    balance = engine.get_trx_balance(address)
    print(f"Current Balance: {balance} TRX")

    required_stake = 5000
    if balance < required_stake:
        print(f"\nERROR: Insufficient TRX balance to stake.")
        print(f"Current Balance: {balance} TRX")
        print(f"Required to Stake: {required_stake} TRX")
        sys.exit(1)

    # Staking 5000 TRX for Energy
    amount_sun = required_stake * 1_000_000
    print(f"\nStaking {required_stake} TRX for ENERGY...")

    # Build FreezeV2 transaction
    payload = {
        "owner_address": TRONAddressHelper.base58_to_hex(address),
        "frozen_balance": amount_sun,
        "resource": "ENERGY"
    }

    try:
        raw_tx = engine._post_request("/wallet/freezebalancev2", payload)
        if "Error" in raw_tx or "error" in raw_tx:
            raise ValueError(f"Failed to construct transaction: {raw_tx}")
        
        # Extract transaction object if wrapped
        if "transaction" in raw_tx:
            raw_transaction = raw_tx["transaction"]
        else:
            raw_transaction = raw_tx

        print("Signing transaction...")
        signed_tx = engine._sign_transaction(raw_transaction, priv_key_bytes)

        print("Broadcasting transaction...")
        broadcast_res = engine._post_request("/wallet/broadcasttransaction", signed_tx)

        if broadcast_res.get("result", False):
            print("\nSUCCESS!")
            tx_id = broadcast_res.get("txid") or raw_transaction.get("txID") or "Unknown"
            print(f"Transaction ID (Hash): {tx_id}")
            print("5000 TRX has been frozen for Energy. It will start generating Energy immediately.")
        else:
            print(f"\nBroadcast failed: {broadcast_res}")
            sys.exit(1)

    except Exception as e:
        print(f"Error executing stake: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
