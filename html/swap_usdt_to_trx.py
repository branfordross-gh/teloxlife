#!/usr/bin/env python3
import os
import sys
import json
import time
import requests
import hashlib
import coincurve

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

def b58_to_hex(addr):
    # Returns hex address starting with 41
    return TRONAddressHelper.base58_to_hex(addr)

def to_32_bytes_hex(val):
    if isinstance(val, int):
        return hex(val)[2:].zfill(64)
    elif isinstance(val, str):
        # Hex address
        clean_addr = val
        if clean_addr.startswith("41"):
            clean_addr = clean_addr[2:]
        return clean_addr.zfill(64)
    else:
        raise ValueError("Invalid type")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 swap_usdt_to_trx.py <USDT_AMOUNT>")
        sys.exit(1)
        
    swap_amount_usdt = float(sys.argv[1])
    amount_in_units = int(swap_amount_usdt * 1_000_000) # 6 decimals
    
    env = load_env()
    mnemonic = env.get("MASTER_MNEMONIC")
    if not mnemonic:
        print("ERROR: MASTER_MNEMONIC not found in environment variables.")
        sys.exit(1)

    # Initialize WalletEngine
    engine = WalletEngine(mnemonic=mnemonic)

    def custom_sign_transaction(raw_transaction: dict, private_key_bytes: bytes) -> dict:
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

    target_index = 6
    address = engine.derive_address(target_index)
    priv_key_bytes = engine.derive_private_key_bytes(target_index)

    print(f"Derived Address: {address}")
    expected_address = "TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu"
    if address != expected_address:
        print(f"WARNING: Derived address {address} does not match expected {expected_address}!")
        sys.exit(1)

    # SunSwap V2 Router and Token info
    router_address = "TKzxdSv2FZKQrEqkKVgp5DcwEXBEKMg2Ax"
    usdt_address = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"
    wtrx_address = "TNUC9Qb1rRpS5CbWLmNMxXBjyFoydXjWFR"
    
    router_hex = b58_to_hex(router_address)
    usdt_hex = b58_to_hex(usdt_address)
    wtrx_hex = b58_to_hex(wtrx_address)
    owner_hex = b58_to_hex(address)

    # 1. Approve USDT
    print(f"\nConstructing approve transaction for {swap_amount_usdt} USDT...")
    approve_param = to_32_bytes_hex(router_hex) + to_32_bytes_hex(amount_in_units)
    approve_payload = {
        "owner_address": owner_hex,
        "contract_address": usdt_hex,
        "function_selector": "approve(address,uint256)",
        "parameter": approve_param,
        "fee_limit": 150000000 # 150 TRX max fee limit
    }
    
    try:
        raw_tx = engine._post_request("/wallet/triggersmartcontract", approve_payload)
        if "Error" in raw_tx or "error" in raw_tx:
            raise ValueError(f"Approve preparation failed: {raw_tx}")
            
        tx_obj = raw_tx.get("transaction", raw_tx)
        signed_tx = engine._sign_transaction(tx_obj, priv_key_bytes)
        print("Broadcasting approve transaction...")
        broadcast_res = engine._post_request("/wallet/broadcasttransaction", signed_tx)
        if not broadcast_res.get("result", False):
            raise ValueError(f"Broadcast failed: {broadcast_res}")
        print("Approve Success! TX ID:", broadcast_res.get("txid"))
    except Exception as e:
        print(f"Error executing approve: {e}")
        sys.exit(1)

    print("Waiting 10 seconds for approve transaction confirmation...")
    time.sleep(10)

    # 2. Swap USDT for TRX
    print(f"\nConstructing swap transaction for {swap_amount_usdt} USDT -> TRX...")
    # Function selector: swapExactTokensForETH(uint256,uint256,address[],address,uint256)
    deadline = int(time.time()) + 1000
    
    # ABI Encoding:
    # 0: amountIn (uint256)
    # 1: amountOutMin (uint256) -> set to 1 for simplicity / slippage
    # 2: path offset (0xa0)
    # 3: to (address)
    # 4: deadline (uint256)
    # 5: path length (2)
    # 6: path[0] (address)
    # 7: path[1] (address)
    swap_param = (
        to_32_bytes_hex(amount_in_units) +
        to_32_bytes_hex(1) +
        to_32_bytes_hex(160) + # 5 words = 160 bytes offset
        to_32_bytes_hex(owner_hex) +
        to_32_bytes_hex(deadline) +
        to_32_bytes_hex(2) + # length of array
        to_32_bytes_hex(usdt_hex) +
        to_32_bytes_hex(wtrx_hex)
    )
    
    swap_payload = {
        "owner_address": owner_hex,
        "contract_address": router_hex,
        "function_selector": "swapExactTokensForETH(uint256,uint256,address[],address,uint256)",
        "parameter": swap_param,
        "fee_limit": 300000000 # 300 TRX max fee limit
    }
    
    try:
        raw_tx = engine._post_request("/wallet/triggersmartcontract", swap_payload)
        if "Error" in raw_tx or "error" in raw_tx:
            raise ValueError(f"Swap preparation failed: {raw_tx}")
            
        tx_obj = raw_tx.get("transaction", raw_tx)
        signed_tx = engine._sign_transaction(tx_obj, priv_key_bytes)
        print("Broadcasting swap transaction...")
        broadcast_res = engine._post_request("/wallet/broadcasttransaction", signed_tx)
        if not broadcast_res.get("result", False):
            raise ValueError(f"Broadcast failed: {broadcast_res}")
        print("\nSWAP SUCCESS!")
        print("Transaction ID (Hash):", broadcast_res.get("txid"))
        print(f"Successfully initiated swap of {swap_amount_usdt} USDT to TRX!")
    except Exception as e:
        print(f"Error executing swap: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
