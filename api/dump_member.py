import os
import sys
from decimal import Decimal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
import models

def run():
    db = SessionLocal()
    try:
        member = db.query(models.Member).filter(models.Member.email == 'ajfarmllc20@gmail.com').first()
        if not member:
            print("Member not found")
            return
        print(f"MEMBER: {member.email} | Rank: {member.rank} | DB Sales: {member.current_cycle_sales} | DB Income: {member.current_cycle_income} | Accum Sales: {member.accumulated_sales} | Accum Income: {member.accumulated_income}")
        
        print("\nORDERS:")
        orders = db.query(models.Order).filter(models.Order.member_id == member.id).order_by(models.Order.created_at.asc()).all()
        for o in orders:
            print(f"  - Order {o.id} | Status: {o.status} | Amount: {o.total_amount} | Created: {o.created_at}")
            
        print("\nTRANSACTIONS:")
        txs = db.query(models.Transaction).filter(models.Transaction.member_id == member.id).order_by(models.Transaction.created_at.asc()).all()
        for t in txs:
            print(f"  - Tx {t.id} | Type: {t.tx_type} | Amount: {t.amount} | Created: {t.created_at} | Desc: {t.description}")
    finally:
        db.close()

if __name__ == '__main__':
    run()
