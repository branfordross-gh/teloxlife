
import database
import models
from sqlalchemy import text

def clear_orders():
    print("--- Clearing Orders ---")
    db = next(database.get_db())
    
    # Order items must be deleted first due to foreign keys
    db.execute(text("TRUNCATE TABLE order_items RESTART IDENTITY CASCADE"))
    db.execute(text("TRUNCATE TABLE orders RESTART IDENTITY CASCADE"))
    
    db.commit()
    print("Orders and order items cleared.")
    db.close()

if __name__ == "__main__":
    clear_orders()
