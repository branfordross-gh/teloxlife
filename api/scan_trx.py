#!/usr/bin/env python3
import os
import sys
import requests

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from core.wallet_engine import WalletEngine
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
            break
    return {**env_data, **os.environ}

def main():
    env = load_env()
    mnemonic = env.get("MASTER_MNEMONIC")
    if not mnemonic:
        print("ERROR: MASTER_MNEMONIC not found in environment variables.")
        sys.exit(1)

    engine = WalletEngine(mnemonic=mnemonic)
    print("Scanning derivation indexes 0 to 100 for TRX balance...")
    
    found_any = False
    for i in range(101):
        addr = engine.derive_address(i)
        # Query TronGrid
        resp = requests.get(f"https://api.trongrid.io/v1/accounts/{addr}")
        if resp.status_code == 200:
            data = resp.json()
            if data.get("data"):
                acct = data["data"][0]
                bal = acct.get("balance", 0) / 1_000_000
                if bal > 0.1:
                    print(f"Index {i}: Address {addr} has {bal} TRX!")
                    found_any = True
                    
    if not found_any:
        print("Scan finished. No TRX found in any of the first 100 derivation indexes.")

if __name__ == "__main__":
    main()
