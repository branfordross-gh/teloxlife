import os
import sys
from decimal import Decimal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
import models

def run():
    db = SessionLocal()
    try:
        members = db.query(models.Member).all()
        for m in members:
            # Let's run the simulation for this member and track renewal events
            orders = db.query(models.Order).filter(
                models.Order.member_id == m.id,
                models.Order.status == 'COMPLETED'
            ).order_by(models.Order.created_at.asc()).all()
            
            earning_types = ['COMMISSION', 'DAILY_DIVIDEND', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS']
            reversal_types = [t + '_REVERSAL' for t in earning_types]
            
            txs = db.query(models.Transaction).filter(
                models.Transaction.member_id == m.id,
                models.Transaction.tx_type.in_(earning_types + reversal_types)
            ).order_by(models.Transaction.created_at.asc()).all()
            
            events = []
            for o in orders:
                events.append(('ORDER', o.created_at, o.total_amount, o))
            for t in txs:
                if t.tx_type == 'RANK_BONUS_REVERSAL' and not t.order_id:
                    continue
                events.append(('TX', t.created_at, t.amount, t))
                
            events.sort(key=lambda x: x[1])
            
            current_cycle_sales = Decimal('0.00')
            current_cycle_income = Decimal('0.00')
            renewals_count = 0
            renewal_dates = []
            
            for ev_type, dt, val, obj in events:
                if ev_type == 'ORDER':
                    personal_purchase = current_cycle_sales
                    mult = Decimal('0.64')
                    if personal_purchase >= Decimal('3000'):
                        mult = Decimal('2.0')
                    cap = personal_purchase * mult
                    
                    if personal_purchase > 0 and current_cycle_income >= cap:
                        current_cycle_sales = val
                        current_cycle_income = Decimal('0.00')
                        renewals_count += 1
                        renewal_dates.append((dt, val))
                    else:
                        current_cycle_sales += val
                elif ev_type == 'TX':
                    current_cycle_income = max(Decimal('0.00'), current_cycle_income + val)
            
            if renewals_count > 0:
                print(f"Member: {m.email} | Renewals count: {renewals_count}")
                for r_dt, r_val in renewal_dates:
                    print(f"  - Renewed at {r_dt} with purchase ${r_val}")
                print(f"  Final Sim: Sales={current_cycle_sales}, Income={current_cycle_income}")
                print(f"  DB State: Sales={m.current_cycle_sales}, Income={m.current_cycle_income}")
    finally:
        db.close()

if __name__ == '__main__':
    run()
