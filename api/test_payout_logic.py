
from decimal import Decimal
import models
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import telox_logic as logic
import database

# Use the engine from the project's database module
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=database.engine)
db = SessionLocal()

def run_simulation():
    print("--- Starting Simulation ---")
    
    # 1. Get test users
    members = db.query(models.Member).all()
    if len(members) < 2:
        print("Need at least 2 members for simulation.")
        return

    # Use the first two members for simulation if they exist
    buyer = members[-1]
    sponsor = members[-2]
    buyer.sponsor_id = sponsor.id
    
    # Reset balances for the test
    buyer.accumulated_sales = Decimal('0')
    sponsor.accumulated_sales = Decimal('1000') # Give sponsor 2 units ($1000)
    sponsor.cash_wallet = Decimal('0')
    sponsor.shopping_wallet = Decimal('0')
    
    db.commit()
    
    print(f"Buyer: {buyer.email}, Sponsor: {sponsor.email} (Sales: {sponsor.accumulated_sales})")

    # 2. Simulate Purchase
    order_total = 1000.0
    print(f"Simulating purchase of ${order_total}...")
    
    # Process
    # logic.process_purchase will trigger Daily Bonus and Commissions
    logic.process_purchase(buyer, order_total, db)
    
    # 3. Verify
    db.refresh(buyer)
    db.refresh(sponsor)
    
    print(f"--- Results ---")
    print(f"Buyer Sales: {buyer.accumulated_sales}")
    print(f"Sponsor Cash Wallet: ${sponsor.cash_wallet}")
    print(f"Sponsor Shopping Wallet: ${sponsor.shopping_wallet}")
    
    txs = db.query(models.Transaction).filter(models.Transaction.member_id == sponsor.id).all()
    print("Transactions for Sponsor:")
    for tx in txs:
        print(f"Tx: {tx.tx_type} | ${tx.amount} | {tx.description}")

run_simulation()
db.close()
