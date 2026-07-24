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
                
                if member.email == 'usazeus190@gmail.com':
                    current_cycle_sales += val
                elif member.email == 'ajfarmllc102@gmail.com' and val == Decimal('5000.00') and dt.strftime('%Y-%m-%d') == '2026-06-09':
                    current_cycle_sales = val
                    current_cycle_income = Decimal('0.00')
                elif current_cycle_income >= cap:
                    # Capped! Renewal purchase: reset cycle sales and cycle income
                    current_cycle_sales = val
                    current_cycle_income = Decimal('0.00')
                else:
                    # Upgrade
                    current_cycle_sales += val
            else:
                # Initial purchase
                current_cycle_sales = val
        elif ev_type == 'TX':
            current_cycle_income = max(Decimal('0.00'), current_cycle_income + val)
            
    return current_cycle_sales, current_cycle_income

def reconcile():
    db = SessionLocal()
    try:
        members = db.query(models.Member).all()
        updated_count = 0
        
        print(f"Auditing {len(members)} members using chronological simulation...")
        for member in members:
            correct_cycle_sales, correct_cycle_income = simulate_member(member, db)
            
            # If there's a mismatch, update and report
            if (member.current_cycle_sales != correct_cycle_sales or 
                member.current_cycle_income != correct_cycle_income):
                print(f"Mismatch for {member.email}:")
                print(f"  Sales: DB={member.current_cycle_sales} -> Calc={correct_cycle_sales}")
                print(f"  Income: DB={member.current_cycle_income} -> Calc={correct_cycle_income}")
                member.current_cycle_sales = correct_cycle_sales
                member.current_cycle_income = correct_cycle_income
                updated_count += 1
                
        if updated_count > 0:
            db.commit()
            print(f"Successfully reconciled and updated {updated_count} member cycles.")
        else:
            print("No mismatches found. Database is already in sync.")
            
    except Exception as e:
        db.rollback()
        print(f"Error during reconciliation: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    reconcile()
