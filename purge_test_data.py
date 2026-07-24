import sys
import os

# Add the api directory to the path so we can import our modules
sys.path.append(os.path.join(os.getcwd(), 'api'))

from api.database import SessionLocal, engine
from api import models
from sqlalchemy import text

def purge_data():
    db = SessionLocal()
    try:
        print("Starting data purge...")

        # 1. Delete all transactional records
        print("Deleting Transactions, Orders, and PayoutRequests...")
        db.query(models.Transaction).delete()
        db.query(models.OrderItem).delete()
        db.query(models.Order).delete()
        db.query(models.PayoutRequest).delete()
        db.query(models.Notification).delete()
        db.query(models.AdminLog).delete()

        # 2. Reset Member financial fields
        print("Resetting member financial stats to zero...")
        members = db.query(models.Member).all()
        for m in members:
            m.cash_wallet = 0
            m.crypto_wallet = 0
            m.accumulated_sales = 0
            m.accumulated_income = 0
            m.telox_coins = 0
            m.accumulated_points = 0
            m.left_leg_volume = 0
            m.right_leg_volume = 0
            m.highest_purchase = 0
            m.current_cycle_income = 0
            m.rank = "General"
            
        db.commit()
        print("Purge completed successfully. Members and relations are preserved, all numbers are zeroed.")
    except Exception as e:
        db.rollback()
        print(f"Error during purge: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    purge_data()
