"""
Fix ajfarmllc18@gmail.com and ajfarmllc19@gmail.com:
Set current_cycle_sales = accumulated_sales since neither member
has ever hit a bonus cap or had a renewal event.
"""
import sys
sys.path.insert(0, '/var/www/teloxlife/api')

from database import SessionLocal
import models
from decimal import Decimal

def fix_member(db, email):
    m = db.query(models.Member).filter(models.Member.email == email).first()
    if not m:
        print(f"  {email}: NOT FOUND!"); return
    
    old_cycle = m.current_cycle_sales
    m.current_cycle_sales = m.accumulated_sales
    
    print(f"  {email}:")
    print(f"    current_cycle_sales: ${old_cycle} -> ${m.current_cycle_sales}")

def run():
    db = SessionLocal()
    try:
        print("Fixing current_cycle_sales for members with no renewal events:\n")
        fix_member(db, 'ajfarmllc18@gmail.com')
        fix_member(db, 'ajfarmllc19@gmail.com')
        db.commit()
        print("\nDone. Both members corrected.")
    except Exception as e:
        db.rollback()
        print(f"ERROR: {e}")
    finally:
        db.close()

if __name__ == '__main__':
    run()
