import database
import models
from sqlalchemy import text

def purge_all_transactions_and_balances():
    db = database.SessionLocal()
    try:
        print("Purging all transaction and balance data...")
        
        # 1. Clear all transactions
        db.query(models.Transaction).delete()
        
        # 2. Reset all member financial data
        # Resets wallets, sales, income, points, volume, rank, etc.
        db.query(models.Member).update({
            models.Member.cash_wallet: 0.00,
            models.Member.shopping_wallet: 0.00,
            models.Member.crypto_wallet: 0.000000,
            models.Member.telox_coins: 0.00,
            models.Member.accumulated_sales: 0.00,
            models.Member.accumulated_income: 0.00,
            models.Member.accumulated_points: 0.00,
            models.Member.left_leg_volume: 0.00,
            models.Member.right_leg_volume: 0.00,
            models.Member.highest_purchase: 0.00,
            models.Member.current_cycle_income: 0.00,
            models.Member.rank: 'General'
        })
        
        # 3. Clear all orders
        db.query(models.OrderItem).delete()
        db.query(models.Order).delete()
        
        db.commit()
        print("All system financial data has been purged and reset.")
    except Exception as e:
        print(f"Error purging data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    purge_all_transactions_and_balances()
