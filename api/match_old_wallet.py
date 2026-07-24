#!/usr/bin/env python3
import os
import sys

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
    target = "TPLhxDHZpSBVj8BuRwgPHdgg5L28ubqX5p"
    print(f"Searching derivation indexes 0 to 5000 for target address {target}...")
    
    found = False
    for i in range(5001):
        addr = engine.derive_address(i)
        if addr == target:
            print(f"\nMATCH FOUND!!!")
            print(f"Derivation Index: {i}")
            print(f"Address: {addr}")
            found = True
            break
            
    if not found:
        print("\nFinished. No match found in the first 5000 derivation indexes.")

if __name__ == "__main__":
    main()
