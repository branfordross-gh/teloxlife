
from decimal import Decimal
import models
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import telox_logic as logic
import database
from datetime import date

# Use the engine from the project's database module
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=database.engine)
db = SessionLocal()

def test_payout_calculation():
    print("--- Testing Payout Calculation ---")
    
    # Get a member (use the first one found)
    member = db.query(models.Member).first()
    if not member:
        print("No members found.")
        return

    print(f"Testing for Member: {member.email} (ID: {member.id})")

    # Add a mock daily bonus transaction for today to check if calculate_expected_payouts picks it up
    today = date.today()
    mock_tx = models.Transaction(
        member_id=member.id,
        tx_type='DAILY_BONUS',
        amount=Decimal('50.00'),
        description='Test Daily Bonus'
    )
    db.add(mock_tx)
    db.commit()
    print(f"Added mock DAILY_BONUS for {today}: $50.00")

    # Call the calculation function
    payouts = logic.calculate_expected_payouts(member, db)
    print(f"Calculated Payouts: {payouts}")

    # Check transactions directly
    txs = db.query(models.Transaction).filter(models.Transaction.member_id == member.id).all()
    print(f"Total transactions found: {len(txs)}")
    
test_payout_calculation()
db.close()
