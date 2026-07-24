import os
import sys
from decimal import Decimal

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
import models
import telox_logic as logic

def process_manual_purchase():
    db = SessionLocal()
    try:
        # Find member
        member = db.query(models.Member).filter(models.Member.email == 'kt74078887@gmail.com').first()
        if not member:
            print("Error: Member kt74078887@gmail.com not found!")
            return
        
        print("="*70)
        print("MEMBER STATE BEFORE PURCHASE")
        print("="*70)
        print(f"  Email:                 {member.email}")
        print(f"  accumulated_sales:     ${member.accumulated_sales}")
        print(f"  current_cycle_sales:   ${member.current_cycle_sales}")
        print(f"  current_cycle_income:  ${member.current_cycle_income}")
        
        # 1. Create order
        order = models.Order(
            member_id=member.id,
            total_amount=Decimal('2000.00'),
            points_earned=Decimal('2000.00'),
            status='COMPLETED'
        )
        db.add(order)
        db.flush()  # Generate order.id
        
        # 2. Create order item
        order_item = models.OrderItem(
            order_id=order.id,
            product_id=1,  # Telox
            quantity=2,
            unit_price=Decimal('1000.00'),
            subtotal=Decimal('2000.00')
        )
        db.add(order_item)
        
        # 3. Process purchase (MLM commissions, cap check, leg volumes)
        logic.process_purchase(member, 2000.00, db, order=order)
        
        # 4. Record purchase transaction
        db.add(models.Transaction(
            member_id=member.id,
            order_id=order.id,
            tx_type='PURCHASE',
            amount=Decimal('2000.00'),
            currency='USD',
            description=f'Order #{str(order.id)[:8]} - Purchase'
        ))
        
        # Commit everything
        db.commit()
        
        print("\n" + "="*70)
        print("MEMBER STATE AFTER PURCHASE")
        print("="*70)
        # Refresh to get updated values from DB
        db.refresh(member)
        print(f"  Email:                 {member.email}")
        print(f"  accumulated_sales:     ${member.accumulated_sales}")
        print(f"  current_cycle_sales:   ${member.current_cycle_sales}")
        print(f"  current_cycle_income:  ${member.current_cycle_income}")
        print(f"  Order ID:              {order.id}")
        print("Manual purchase processed successfully!")
        
    except Exception as e:
        db.rollback()
        print(f"Error occurred: {e}")
        raise
    finally:
        db.close()

if __name__ == '__main__':
    process_manual_purchase()
