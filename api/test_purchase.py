import os
import sys

sys.path.append(os.path.join(os.getcwd(), 'api'))

from decimal import Decimal
import models
from sqlalchemy.orm import sessionmaker
import telox_logic as logic
from database import engine

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

def make_purchase():
    buyer = db.query(models.Member).filter(models.Member.email == "usazeus@gmail.com").first()
    if not buyer:
        print("Buyer not found")
        return
        
    print(f"Buyer: {buyer.email}, Sponsor ID: {buyer.sponsor_id}")
    
    order = models.Order(member_id=buyer.id, total_amount=10000, points_earned=10000)
    db.add(order)
    db.commit()
    
    logic.process_purchase(buyer, 10000.0, db, order=order)
    
    # Manually add the PURCHASE transaction because checkout usually does it
    db.add(models.Transaction(
        member_id=buyer.id,
        order_id=order.id,
        tx_type='PURCHASE',
        amount=Decimal('10000.0'),
        currency='USD',
        description=f'Order #{str(order.id)[:8]} - Purchase'
    ))
    db.commit()
    
    sponsor = db.query(models.Member).filter(models.Member.id == buyer.sponsor_id).first()
    if sponsor:
        print(f"Sponsor {sponsor.email} cash wallet is now: {sponsor.cash_wallet}")

make_purchase()
db.close()
