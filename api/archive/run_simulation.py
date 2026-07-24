import database
import models
import telox_telox_logic.as logic
from sqlalchemy.orm import Session
from decimal import Decimal
import uuid

def run_simulation():
    db = database.SessionLocal()
    try:
        # 1. Setup minimal members
        # Get or setup members
        root = db.query(models.Member).filter(models.Member.email == "root@telox.com").first()
        if not root:
            root = models.Member(email="root@telox.com", hashed_password="hashed", telox_id="ROOT01", rank="General")
            db.add(root)
            db.commit()
            db.refresh(root)
            
        # Setup root
        root = db.query(models.Member).filter(models.Member.email == "root@telox.com").first()
        if not root:
            root = models.Member(email="root@telox.com", hashed_password="hashed", telox_id="ROOT01", rank="General")
            db.add(root)
            db.commit()
            db.refresh(root)
            
        # Get or setup members
        root = db.query(models.Member).filter(models.Member.email == "root@telox.com").first()
        if not root:
            root = models.Member(email="root@telox.com", hashed_password="hashed", telox_id="ROOT01", rank="General")
            db.add(root)
            db.commit()
            db.refresh(root)
            
        m1 = db.query(models.Member).filter(models.Member.email == "m1@telox.com").first()
        if not m1:
            m1 = models.Member(email="m1@telox.com", hashed_password="hashed", telox_id="M10001", sponsor_id=root.id, parent_id=root.id, position="LEFT", rank="General")
            db.add(m1)
            db.commit()
            db.refresh(m1)

        m2 = db.query(models.Member).filter(models.Member.email == "m2@telox.com").first()
        if not m2:
            m2 = models.Member(email="m2@telox.com", hashed_password="hashed", telox_id="M20001", sponsor_id=m1.id, parent_id=m1.id, position="LEFT", rank="General")
            db.add(m2)
            db.commit()
            db.refresh(m2)
            
        # Ensure sponsors are linked
        m2.sponsor_id = m1.id
        db.commit()
        
        # 2. Simulate Sales
        print(f"--- Simulating Sales for Member {m2.telox_id} ---")
        
        # Order 1: $4,000 for M2
        order1 = models.Order(member_id=m2.id, total_amount=Decimal('4000.00'), status='COMPLETED')
        db.add(order1)
        db.commit()
        telox_logic.process_purchase(m2, 4000.0, db, order=order1)
        db.commit()
        
        print(f"M2 Rank: {m2.rank}")
        print(f"M2 Accumulated Sales: {m2.accumulated_sales}")
        print(f"M1 Accumulated Sales (Network): {m1.accumulated_sales + m1.left_leg_volume + m1.right_leg_volume}")

        # 3. Simulate Rank Update (Require 30% leg balance)
        # M2 needs network volume (total: $54k). 
        # Add volume to legs of M2 to trigger rank.
        m2.left_leg_volume = Decimal('27000.00')
        m2.right_leg_volume = Decimal('23000.00') # 23k/54k = 42% balance (OK)
        db.commit()
        telox_logic.check_and_update_rank(m2, db)
        db.commit()
        
        # 4. Simulate Rank failure due to leg balance
        m3 = db.query(models.Member).filter(models.Member.email == "m3@telox.com").first()
        if not m3:
            m3 = models.Member(email="m3@telox.com", hashed_password="hashed", telox_id="M30001", sponsor_id=root.id, parent_id=root.id, position="RIGHT", rank="General")
            db.add(m3)
            db.commit()
            db.refresh(m3)
        m3.accumulated_sales = Decimal('50000.00')
        m3.left_leg_volume = Decimal('50000.00')
        m3.right_leg_volume = Decimal('0.00') 
        db.commit()
        telox_logic.check_and_update_rank(m3, db)
        db.commit()
        print(f"M3 Rank (50k sales, 0% balance): {m3.rank}")
        
    except Exception as e:
        print(f"Simulation error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    run_simulation()
