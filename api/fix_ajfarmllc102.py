from database import SessionLocal
import models
from decimal import Decimal

def fix_member():
    db = SessionLocal()
    try:
        m = db.query(models.Member).filter(models.Member.email == 'ajfarmllc102@gmail.com').first()
        if not m:
            print("Member ajfarmllc102@gmail.com not found!")
            return
            
        print("Before fix:")
        print(f"  Email: {m.email}")
        print(f"  Accumulated Sales: {m.accumulated_sales}")
        print(f"  Cash Wallet: {m.cash_wallet}")
        print(f"  Accumulated Income: {m.accumulated_income}")
        
        # We update accumulated_sales to $14000.00 (Order sum)
        m.accumulated_sales = Decimal('14000.00')
        
        # Credit the cash wallet and accumulated income by $747.24 (underpaid amount)
        adj_amount = Decimal('747.24')
        m.cash_wallet += adj_amount
        m.accumulated_income += adj_amount
        
        # Add the transaction log
        tx = models.Transaction(
            member_id=m.id,
            tx_type='DAILY_DIVIDEND_ADJUSTMENT',
            amount=adj_amount,
            currency='USD',
            description='Daily dividend adjustment: Corrected units from 10 to 28 based on corrected accumulated sales of $14,000.00 (underpaid $747.24 during 2026-06-17 to 2026-06-20).'
        )
        db.add(tx)
        
        db.commit()
        
        print("\nAfter fix:")
        print(f"  Email: {m.email}")
        print(f"  Accumulated Sales: {m.accumulated_sales}")
        print(f"  Cash Wallet: {m.cash_wallet}")
        print(f"  Accumulated Income: {m.accumulated_income}")
        print("Fix applied successfully.")
        
    except Exception as e:
        db.rollback()
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == '__main__':
    fix_member()
