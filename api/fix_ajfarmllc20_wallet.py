import sys
import os
import requests
from decimal import Decimal

# Add path so we can import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import database
import models

def main():
    db = database.SessionLocal()
    try:
        # 1. Retrieve the member
        email = "ajfarmllc20@gmail.com"
        member = db.query(models.Member).filter(models.Member.email == email).first()
        if not member:
            print(f"Error: Member {email} not found.")
            return

        print(f"Found member: {member.email}")
        print(f"Current usdt_deposit_address: {member.usdt_deposit_address}")
        print(f"Current usdt_wallet_address: {member.usdt_wallet_address}")
        print(f"Current derivation_index: {member.usdt_derivation_index}")

        # 2. Call the wallet-backend to generate a fresh derived address with v2 invoice ID
        WALLET_API_URL = os.getenv("WALLET_API_URL", "https://crypto.teloxlife.com")
        print(f"Calling wallet backend at: {WALLET_API_URL}/wallet/generate")
        
        resp = requests.post(
            f"{WALLET_API_URL}/wallet/generate",
            json={"amount": 1.0, "invoice_id": f"member-{member.id}-v2"},
            timeout=15
        )
        if resp.status_code != 201:
            print(f"Error generating wallet address from backend: {resp.text}")
            return
            
        result = resp.json()
        new_address = result["address"]
        new_index = result.get("derivation_index")
        print(f"Successfully generated new company-owned address: {new_address} (Index: {new_index})")

        # 3. Update database fields
        # Keep usdt_wallet_address as their personal withdrawal address
        # Set usdt_deposit_address to the newly generated company-owned address
        member.usdt_deposit_address = new_address
        member.usdt_derivation_index = new_index
        member.usdt_wallet_status = "APPROVED"
        
        # Log this admin action
        admin_log = models.AdminLog(
            admin_id=member.id, # self-logged or system logged
            target_type="MEMBER",
            target_id=str(member.id),
            action="GENERATE_USDT_DEPOSIT_WALLET",
            new_value=f"USDT deposit address generated: {new_address}, Index: {new_index}. Payout address remains: {member.usdt_wallet_address}"
        )
        db.add(admin_log)
        db.commit()
        
        print("Database updated successfully!")
        print(f"New configuration:")
        print(f"Email: {member.email}")
        print(f"Deposit Address (TeloX): {member.usdt_deposit_address}")
        print(f"Payout Address (Personal): {member.usdt_wallet_address}")
        print(f"Derivation Index: {member.usdt_derivation_index}")
        
    except Exception as e:
        print(f"Exception: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
