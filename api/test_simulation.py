import os
import sys
from decimal import Decimal

# Add current directory to path so we can import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
import models

def simulate_member(member, db):
    # Fetch all completed orders
    orders = db.query(models.Order).filter(
        models.Order.member_id == member.id,
        models.Order.status == 'COMPLETED'
    ).order_by(models.Order.created_at.asc()).all()
    
    # Fetch all incentive transactions
    earning_types = ['COMMISSION', 'DAILY_DIVIDEND', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS']
    reversal_types = [t + '_REVERSAL' for t in earning_types]
    
    txs = db.query(models.Transaction).filter(
        models.Transaction.member_id == member.id,
        models.Transaction.tx_type.in_(earning_types + reversal_types)
    ).order_by(models.Transaction.created_at.asc()).all()
    
    # Combine and sort chronologically
    events = []
    for o in orders:
        events.append(('ORDER', o.created_at, o.total_amount, o))
    for t in txs:
        # Ignore administrative RANK_BONUS_REVERSAL for cycle progress
        if t.tx_type == 'RANK_BONUS_REVERSAL' and not t.order_id:
            continue
        events.append(('TX', t.created_at, t.amount, t))
        
    events.sort(key=lambda x: x[1])
    
    current_cycle_sales = Decimal('0.00')
    current_cycle_income = Decimal('0.00')
    highest_purchase = Decimal('0.00')
    accumulated_sales = Decimal('0.00')
    
    for ev_type, dt, val, obj in events:
        if ev_type == 'ORDER':
            # Stats before this order completed
            accum_sales_before = accumulated_sales
            highest_purchase_before = highest_purchase
            
            # Update stats with this order
            accumulated_sales += val
            if val > highest_purchase:
                highest_purchase = val
                
            personal_purchase = current_cycle_sales
            if personal_purchase > 0:
                # Determine cap multiplier
                if accum_sales_before < Decimal('3000'):
                    mult = Decimal('0.64')
                else:
                    r = member.rank or 'General'
                    if r in ('Director', 'Master', 'Globalist'):
                        mult = Decimal('3.0')
                    else:
                        mult = Decimal('2.0')
                cap = highest_purchase_before * mult
                
                if current_cycle_income >= cap:
                    # Capped! Renewal purchase: reset cycle sales and cycle income
                    current_cycle_sales = val
                    current_cycle_income = Decimal('0.00')
                    print(f"[{dt}] RENEWAL purchase: ${val} | Reset cycle sales to ${val}, income to $0.00")
                else:
                    # Upgrade
                    current_cycle_sales += val
                    print(f"[{dt}] Upgrade purchase: ${val} | Cycle sales increased to ${current_cycle_sales}")
            else:
                # Initial purchase
                current_cycle_sales = val
                print(f"[{dt}] Initial purchase: ${val} | Cycle sales set to ${current_cycle_sales}")
        elif ev_type == 'TX':
            current_cycle_income = max(Decimal('0.00'), current_cycle_income + val)
            
    return current_cycle_sales, current_cycle_income

def test():
    db = SessionLocal()
    try:
        for email in ['ajfarmllc20@gmail.com', 'ajfarmllc158@gmail.com']:
            m = db.query(models.Member).filter(models.Member.email == email).first()
            if m:
                print(f"\n--- Simulating {email} ---")
                sales, income = simulate_member(m, db)
                print(f"Result: Sales={sales}, Income={income}")
                print(f"DB Current values: Sales={m.current_cycle_sales}, Income={m.current_cycle_income}")
    finally:
        db.close()

if __name__ == '__main__':
    test()
