import sys
import os
from decimal import Decimal

# Add path so we can import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import database
import models

def main():
    db = database.SessionLocal()
    try:
        email = "ajfarmllc20@gmail.com"
        member = db.query(models.Member).filter(models.Member.email == email).first()
        if not member:
            print(f"Error: Member {email} not found.")
            return

        print(f"Found member: {member.email}")
        
        # 1. Restore their deposit address to Index 5 (where the 100 USDT is sitting on-chain)
        member.usdt_deposit_address = "TLowbcnjdB7qbr8M8vKVini6PsfWxKovg6"
        member.usdt_derivation_index = 5
        member.usdt_wallet_address = "TLowbcnjdB7qbr8M8vKVini6PsfWxKovg6"
        
        # 2. Credit the 100.00 USDT to their crypto_wallet balance
        member.crypto_wallet = Decimal("100.00")
        
        # 3. Create or update USDT Transaction log
        # Check if we already have a deposit log
        tx_hash = "a5b46b9f80f627bcf3f48f1a559b12eb1befe9c0c9b166a11ae81acc8699c778"
        
        existing_tx = db.query(models.UsdtTransaction).filter(
            models.UsdtTransaction.tx_hash == tx_hash,
            models.UsdtTransaction.tx_type == "deposit"
        ).first()
        
        if not existing_tx:
            usdt_tx = models.UsdtTransaction(
                member_id=member.id,
                tx_type="deposit",
                amount=Decimal("100.00"),
                fee=Decimal("0"),
                status="completed",
                tx_hash=tx_hash,
                to_address="TLowbcnjdB7qbr8M8vKVini6PsfWxKovg6",
                description="USDT Payout Credited as Internal USDT Wallet Balance"
            )
            db.add(usdt_tx)
            
            # Log general transaction
            db_tx = models.Transaction(
                member_id=member.id,
                tx_type="USDT_DEPOSIT",
                amount=100.00,
                description=f"USDT balance credited: 100.00 USDT (TX: {tx_hash[:16]}...)"
            )
            db.add(db_tx)
            print("Logged new deposit transaction.")
        else:
            print("Deposit transaction was already logged.")
            
        # Log this admin action
        admin_log = models.AdminLog(
            admin_id=member.id,
            target_type="MEMBER",
            target_id=str(member.id),
            action="CREDIT_USDT_BALANCE",
            new_value=f"Restored deposit address to Index 5 and credited 100.00 USDT balance"
        )
        db.add(admin_log)
        
        db.commit()
        print("Database updated successfully!")
        print(f"Member email: {member.email}")
        print(f"USDT Wallet/Deposit Address: {member.usdt_deposit_address}")
        print(f"USDT Balance: {member.crypto_wallet} USDT")
        
    except Exception as e:
        print(f"Exception: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
