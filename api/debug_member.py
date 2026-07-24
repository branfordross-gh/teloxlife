import os
import sys
from decimal import Decimal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
import models

def run(email):
    db = SessionLocal()
    try:
        member = db.query(models.Member).filter(models.Member.email == email).first()
        if not member:
            print("Member not found")
            return
            
        print(f"\nCHRONOLOGICAL AUDIT FOR {member.email}:")
        orders = db.query(models.Order).filter(
            models.Order.member_id == member.id,
            models.Order.status == 'COMPLETED'
        ).order_by(models.Order.created_at.asc()).all()
        
        earning_types = ['COMMISSION', 'DAILY_DIVIDEND', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS']
        reversal_types = [t + '_REVERSAL' for t in earning_types]
        
        txs = db.query(models.Transaction).filter(
            models.Transaction.member_id == member.id,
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
        
        for ev_type, dt, val, obj in events:
            if ev_type == 'ORDER':
                personal_purchase = current_cycle_sales
                mult = Decimal('0.64')
                if personal_purchase >= Decimal('3000'):
                    rank_info = models.RANK_REQUIREMENTS.get(member.rank) if hasattr(models, 'RANK_REQUIREMENTS') else None
                    if not rank_info:
                        mult = Decimal('2.0')
                    else:
                        mult = Decimal(str(rank_info['cap']))
                cap = personal_purchase * mult
                
                print(f"[{dt}] ORDER: {obj.id} | Amount: {val} | Before: Sales={current_cycle_sales}, Income={current_cycle_income}, Cap={cap}")
                
                if personal_purchase > 0 and current_cycle_income >= cap:
                    current_cycle_sales = val
                    current_cycle_income = Decimal('0.00')
                    print(f"  -> RENEWAL! New Sales={current_cycle_sales}, New Income={current_cycle_income}")
                else:
                    current_cycle_sales += val
                    print(f"  -> UPGRADE/INITIAL! New Sales={current_cycle_sales}")
            elif ev_type == 'TX':
                current_cycle_income = max(Decimal('0.00'), current_cycle_income + val)
                print(f"[{dt}] TX: {obj.tx_type} | Amount: {val} | New Income={current_cycle_income}")
                
        print(f"\nFINAL STATE: Sales={current_cycle_sales}, Income={current_cycle_income}")
        print(f"DB State: Sales={member.current_cycle_sales}, Income={member.current_cycle_income}")
    finally:
        db.close()

if __name__ == '__main__':
    if len(sys.argv) > 1:
        run(sys.argv[1])
    else:
        run('ajfarmllc20@gmail.com')
