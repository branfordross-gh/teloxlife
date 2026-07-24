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
            # Let's count completed orders
            orders = db.query(models.Order).filter(
                models.Order.member_id == m.id,
                models.Order.status == 'COMPLETED'
            ).order_by(models.Order.created_at.asc()).all()
            if len(orders) > 1:
                print(f"Member: {m.email} | Rank: {m.rank} | DB Sales: {m.current_cycle_sales} | DB Income: {m.current_cycle_income}")
                print("  Orders:")
                for o in orders:
                    print(f"    - Order {o.id}: amount {o.total_amount} at {o.created_at}")
                # Let's see transactions
                txs = db.query(models.Transaction).filter(
                    models.Transaction.member_id == m.id,
                    models.Transaction.amount > 0
                ).order_by(models.Transaction.created_at.asc()).all()
                total_inc = sum(t.amount for t in txs if t.tx_type in ['COMMISSION', 'DAILY_DIVIDEND', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS'])
                print(f"  Total Active Incentives sum: {total_inc}")
    finally:
        db.close()

if __name__ == '__main__':
    run()
