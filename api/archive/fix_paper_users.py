import os
import sys
from decimal import Decimal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database import SessionLocal
import models
from auth import generate_alt_id

def fix_paper_users():
    db = SessionLocal()
    try:
        # Find members created from the paper seed (they have a password we know or rank derived from sales without transactions)
        # We can identify them because their email ends with @teloxnetwork.com
        paper_members = db.query(models.Member).filter(models.Member.email.like("%@teloxnetwork.com")).all()
        
        count = 0
        for m in paper_members:
            # Re-assign Telox ID
            new_id = generate_alt_id()
            # Ensure uniqueness
            while db.query(models.Member).filter(models.Member.telox_id == new_id).first():
                new_id = generate_alt_id()
            
            print(f"Updating {m.email}: {m.telox_id} -> {new_id}")
            # If we want to save the old paper ID somewhere we could, but user just said replace it
            m.telox_id = new_id
            
            # Record a transaction if they have accumulated sales but no 'PURCHASE' transaction
            has_purchase = db.query(models.Transaction).filter(
                models.Transaction.member_id == m.id,
                models.Transaction.tx_type == "PURCHASE"
            ).first()
            
            if m.accumulated_sales > 0 and not has_purchase:
                tx = models.Transaction(
                    member_id=m.id,
                    tx_type='PURCHASE',
                    amount=m.accumulated_sales,
                    description='bulk updating from old records'
                )
                db.add(tx)
                print(f"Added bulk transaction for {m.email} of ${m.accumulated_sales}")
            
            count += 1
            
        db.commit()
        print(f"Fixed {count} users.")
    except Exception as e:
        print(e)
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    fix_paper_users()
