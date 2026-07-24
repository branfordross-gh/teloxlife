
from decimal import Decimal
import models
import database
from sqlalchemy.orm import Session

def reset_database():
    print("--- Resetting Financial Data ---")
    db = next(database.get_db())
    
    # 1. Truncate transactions
    db.query(models.Transaction).delete()
    
    # 2. Reset members
    members = db.query(models.Member).all()
    for m in members:
        m.cash_wallet = Decimal('0')
        m.shopping_wallet = Decimal('0')
        m.crypto_wallet = Decimal('0')
        m.accumulated_sales = Decimal('0')
        m.accumulated_income = Decimal('0')
        m.accumulated_points = Decimal('0')
        m.telox_coins = Decimal('0')
        m.current_cycle_income = Decimal('0')
        m.highest_purchase = Decimal('0')
        # We generally keep rank or reset it to 'General'? 
        # User requested scratch, usually implies rank reset too.
        m.rank = 'General'
        m.left_leg_volume = Decimal('0')
        m.right_leg_volume = Decimal('0')

    db.commit()
    print("All transactions cleared and member balances/stats reset to zero.")
    db.close()

if __name__ == "__main__":
    reset_database()
