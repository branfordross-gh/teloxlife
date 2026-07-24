import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database import SessionLocal
import models

def fix_bulk_orders():
    db = SessionLocal()
    try:
        txs = db.query(models.Transaction).filter(models.Transaction.description == 'bulk updating from old records').all()
        count = 0
        for tx in txs:
            # Check if an order already exists for this member with this exact amount and same time approx.
            # Easiest way is to check if there are ANY orders for this user since we just imported them.
            existing = db.query(models.Order).filter(
                models.Order.member_id == tx.member_id,
                models.Order.total_amount == tx.amount
            ).first()
            
            if not existing:
                order = models.Order(
                    member_id=tx.member_id,
                    total_amount=tx.amount,
                    points_earned=0, # or calculate if needed
                    status="COMPLETED"
                )
                db.add(order)
                count += 1
                
        db.commit()
        print(f"Created {count} Order records from bulk transactions.")
    except Exception as e:
        print(e)
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    fix_bulk_orders()
