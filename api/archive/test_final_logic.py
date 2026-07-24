import database
import models
import telox_telox_logic.as logic
from sqlalchemy.orm import Session
from decimal import Decimal

def run_verified_simulation():
    db = database.SessionLocal()
    try:
        # 1. Setup minimal members
        # Root (Top)
        root = models.Member(email="root@telox.com", hashed_password="hashed", telox_id="ROOT01", rank="General")
        db.add(root)
        db.commit()
        db.refresh(root)
        
        # M1 (Sponsor) - Setup as Director
        m1 = models.Member(email="m1@telox.com", hashed_password="hashed", telox_id="M10001", sponsor_id=root.id, parent_id=root.id, position="LEFT", rank="General")
        db.add(m1)
        db.commit()
        db.refresh(m1)
        
        # M2 (New Member)
        m2 = models.Member(email="m2@telox.com", hashed_password="hashed", telox_id="M20001", sponsor_id=m1.id, parent_id=m1.id, position="LEFT", rank="General")
        db.add(m2)
        db.commit()
        db.refresh(m2)
        
        # 2. Qualify M1 as Director
        # Director needs $10k personal + $500k Network + 30% balance
        m1.accumulated_sales = Decimal('10000.00')
        m1.left_leg_volume = Decimal('250000.00')
        m1.right_leg_volume = Decimal('250000.00')
        db.commit()
        telox_logic.check_and_update_rank(m1, db)
        db.commit()
        print(f"M1 Qualified Rank: {m1.rank}")
        
        # 3. Simulate sale for M2
        print(f"--- Simulating Sale for Member {m2.telox_id} (Sponsor {m1.telox_id}) ---")
        
        # Order: $10,000 for M2
        order = models.Order(member_id=m2.id, total_amount=Decimal('10000.00'), status='COMPLETED')
        db.add(order)
        db.commit()
        telox_logic.process_purchase(m2, 10000.0, db, order=order)
        db.commit()
        
        # 4. Check Transactions
        txns = db.query(models.Transaction).filter(models.Transaction.tx_type == 'COMMISSION').all()
        for t in txns:
            print(f'Ledger Entry: {t.description}')
            
    except Exception as e:
        print(f"Simulation error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    run_verified_simulation()
