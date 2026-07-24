"""
Check and correct sponsoring commission for ajfarmllc16@gmail.com.
Sponsor: ajfarmllc16@gmail.com
Sponsored: ajfarmllc17@gmail.com (Joung)
Joung's order: 326fb4d7-8a2c-46ae-b26d-bbf4c7e84bfc ($3000.00) completed on 2026-06-16 00:14:19.
Sponsor's first purchase: completed on 2026-06-16 00:15:57 (1m38s later).
Because of the timing, the sponsor had highest_purchase < 500 at the moment of Joung's purchase,
so the 10% sponsoring commission ($300.00) was not paid.

We will:
1. Credit the 10% sponsoring commission ($300.00) to ajfarmllc16@gmail.com.
2. Update her cash_wallet, accumulated_income, and current_cycle_income.
3. Log the COMMISSION transaction linked to the order.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from decimal import Decimal
from database import SessionLocal
import models

def main():
    db = SessionLocal()
    try:
        sponsor = db.query(models.Member).filter(models.Member.email == 'ajfarmllc16@gmail.com').first()
        sponsored = db.query(models.Member).filter(models.Member.email == 'ajfarmllc17@gmail.com').first()
        
        if not sponsor:
            print("ERROR: Sponsor ajfarmllc16@gmail.com not found!")
            return
        if not sponsored:
            print("ERROR: Sponsored member ajfarmllc17@gmail.com not found!")
            return
            
        print("=" * 70)
        print("SPONSOR COMMISSION CORRECTION")
        print(f"Sponsor: {sponsor.email} ({sponsor.full_name})")
        print(f"Sponsored: {sponsored.email} ({sponsored.full_name})")
        print("=" * 70)
        
        # Check order of sponsored member
        order = db.query(models.Order).filter(
            models.Order.member_id == sponsored.id,
            models.Order.status == 'COMPLETED'
        ).first()
        
        if not order:
            print("ERROR: No completed order found for sponsored member!")
            return
            
        print(f"Sponsored Order ID: {order.id}")
        print(f"Amount: ${order.total_amount}")
        print(f"Completed At: {order.created_at}")
        
        # Sponsoring commission should be 10% of order amount
        commission_amount = Decimal(str(order.total_amount)) * Decimal('0.10')
        print(f"Expected Commission (10%): ${commission_amount}")
        
        # Check if already paid
        existing_tx = db.query(models.Transaction).filter(
            models.Transaction.member_id == sponsor.id,
            models.Transaction.order_id == order.id,
            models.Transaction.tx_type == 'COMMISSION'
        ).first()
        
        if existing_tx:
            print(f"WARNING: Commission already exists for this order! Amount: ${existing_tx.amount}")
            return
            
        # Check for any other COMMISSION for this order
        other_txs = db.query(models.Transaction).filter(
            models.Transaction.order_id == order.id,
            models.Transaction.tx_type == 'COMMISSION'
        ).all()
        if other_txs:
            print(f"WARNING: Other commissions paid for this order: {[(tx.member_id, tx.amount) for tx in other_txs]}")
            
        # Print Sponsor BEFORE State
        print(f"\n--- Sponsor BEFORE State ---")
        print(f"  cash_wallet:        ${sponsor.cash_wallet}")
        print(f"  accumulated_income: ${sponsor.accumulated_income}")
        print(f"  current_cycle_income: ${sponsor.current_cycle_income}")
        
        # Perform update
        sponsor.cash_wallet += commission_amount
        sponsor.accumulated_income += commission_amount
        sponsor.current_cycle_income += commission_amount
        
        # Create transaction
        description = f"Sponsoring Commission (10%) [House Account]: ${commission_amount:.2f} from {sponsored.email} | Purchase ${order.total_amount:.2f}"
        tx = models.Transaction(
            member_id=sponsor.id,
            order_id=order.id,
            tx_type='COMMISSION',
            amount=commission_amount,
            currency='USD',
            description=description
        )
        db.add(tx)
        
        # Create Notification
        notif = models.Notification(
            member_id=sponsor.id,
            title='Sponsoring Commission Received / 추천 수당 지급',
            content=f"You have received a sponsoring commission of ${commission_amount:.2f} from {sponsored.full_name}'s purchase."
        )
        db.add(notif)
        
        db.flush()
        db.refresh(sponsor)
        
        # Print Sponsor AFTER State
        print(f"\n--- Sponsor AFTER State ---")
        print(f"  cash_wallet:        ${sponsor.cash_wallet}")
        print(f"  accumulated_income: ${sponsor.accumulated_income}")
        print(f"  current_cycle_income: ${sponsor.current_cycle_income}")
        
        db.commit()
        print("\n✅ SUCCESS: Commission added successfully and database committed.")
        
    except Exception as e:
        db.rollback()
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    main()
