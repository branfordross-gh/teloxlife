
from decimal import Decimal
import models
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import telox_logic as logic
import database
from datetime import date, timedelta

# Use the engine from the project's database module
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=database.engine)
db = SessionLocal()

def test_payout_calculation():
    print("--- Testing Payout Calculation ---")
    
    # Get a member
    member = db.query(models.Member).first()
    if not member:
        print("No members found.")
        return

    print(f"Testing for Member: {member.email} (ID: {member.id})")

    # Add mock transactions
    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    start_of_month = today.replace(day=1)
    
    # Daily
    db.add(models.Transaction(member_id=member.id, tx_type='DAILY_BONUS', amount=Decimal('50.00'), description='Daily', created_at=today))
    
    # Weekly (using Monday)
    db.add(models.Transaction(member_id=member.id, tx_type='COMMISSION', amount=Decimal('100.00'), description='Weekly', created_at=start_of_week))
    
    # Monthly (using 1st)
    db.add(models.Transaction(member_id=member.id, tx_type='COMMISSION', amount=Decimal('200.00'), description='Monthly', created_at=start_of_month))
    
    db.commit()
    print("Added mock transactions for Daily, Weekly, and Monthly.")

    # Call the calculation function
    payouts = logic.calculate_expected_payouts(member, db)
    print(f"Calculated Payouts: {payouts}")
    
test_payout_calculation()
db.close()
