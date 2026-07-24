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

def test_commission():
    # Find two members
    members = db.query(models.Member).limit(2).all()
    if len(members) < 2:
        print("Not enough members")
        return
        
    buyer = members[0]
    sponsor = members[1]
    
    buyer.sponsor_id = sponsor.id
    
    print(f"Buyer: {buyer.email}, Sponsor: {sponsor.email}")
    print(f"Sponsor highest_purchase before: {sponsor.highest_purchase}")
    print(f"Sponsor cash_wallet before: {sponsor.cash_wallet}")
    
    # Clean transactions
    db.query(models.Transaction).filter(models.Transaction.member_id.in_([buyer.id, sponsor.id])).delete()
    
    # Process purchase
    logic.process_purchase(buyer, 1000.0, db)
    
    db.refresh(sponsor)
    
    print(f"Sponsor cash_wallet after: {sponsor.cash_wallet}")
    
    txs = db.query(models.Transaction).filter(models.Transaction.member_id == sponsor.id).all()
    for tx in txs:
        print(f"Tx: {tx.tx_type} | ${tx.amount} | {tx.description}")

test_commission()
db.close()
