import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Use the DB URL from database.py logic
SQLALCHEMY_DATABASE_URL = "postgresql://postgres:a1066727@127.0.0.1/teloxlife"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def purge_data():
    db = SessionLocal()
    try:
        print("Purging transactions, orders, and admin logs...")
        db.execute(text("TRUNCATE TABLE transactions CASCADE;"))
        db.execute(text("TRUNCATE TABLE orders CASCADE;"))
        db.execute(text("TRUNCATE TABLE admin_logs CASCADE;"))
        
        print("Resetting member balances and volumes...")
        db.execute(text("""
            UPDATE members 
            SET cash_wallet = 0, 
                shopping_wallet = 0, 
                accumulated_sales = 0, 
                accumulated_income = 0,
                left_leg_volume = 0,
                right_leg_volume = 0,
                rank = 'General';
        """))
        
        db.commit()
        print("Purge complete.")
    except Exception as e:
        db.rollback()
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    purge_data()
