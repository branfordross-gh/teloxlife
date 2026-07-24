"""
Adjust the member ajfarmllc190@gmail.com:
1. Update current_cycle_sales to 10000.00 (Purchase since renew).
2. Reset password back to "123123".
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from decimal import Decimal
from database import SessionLocal
import models
import auth

MEMBER_EMAIL = 'ajfarmllc190@gmail.com'

def main():
    db = SessionLocal()
    try:
        member = db.query(models.Member).filter(models.Member.email == MEMBER_EMAIL).first()
        if not member:
            print(f"ERROR: Member {MEMBER_EMAIL} not found!")
            return
            
        print("=" * 70)
        print(f"ADJUSTING MEMBER: {member.email}")
        print("=" * 70)
        
        # BEFORE State
        print(f"\n--- BEFORE State ---")
        print(f"  current_cycle_sales:  ${member.current_cycle_sales}")
        print(f"  accumulated_sales:    ${member.accumulated_sales}")
        print(f"  highest_purchase:     ${member.highest_purchase}")
        print(f"  hashed_password:      {member.hashed_password}")
        
        # Adjust values
        # Update current_cycle_sales to 10000.00
        member.current_cycle_sales = Decimal('10000.00')
        
        # Reset password back to "123123"
        new_password_hash = auth.get_password_hash("123123")
        member.hashed_password = new_password_hash
        
        db.flush()
        db.refresh(member)
        
        # AFTER State
        print(f"\n--- AFTER State ---")
        print(f"  current_cycle_sales:  ${member.current_cycle_sales}")
        print(f"  accumulated_sales:    ${member.accumulated_sales}")
        print(f"  highest_purchase:     ${member.highest_purchase}")
        print(f"  hashed_password:      {member.hashed_password}")
        
        # Verify it works
        verified = auth.verify_password("123123", member.hashed_password)
        print(f"  Password Verification with '123123': {verified}")
        
        db.commit()
        print("\n✅ SUCCESS: Member details adjusted and database committed.")
        
    except Exception as e:
        db.rollback()
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    main()
