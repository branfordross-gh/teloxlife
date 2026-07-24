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
    target_index = 6
    address = engine.derive_address(target_index)
    priv_key_bytes = engine.derive_private_key_bytes(target_index)
    
    # Convert bytes to hex string
    priv_key_hex = priv_key_bytes.hex()
    
    print("\n==================================================")
    print("CORPORATE WALLET DETAILS (Index 6)")
    print("==================================================")
    print(f"Address:     {address}")
    print(f"Private Key: {priv_key_hex}")
    print("==================================================\n")

if __name__ == "__main__":
    main()
