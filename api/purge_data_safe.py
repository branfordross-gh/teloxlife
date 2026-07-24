import models, database
from sqlalchemy.orm import sessionmaker
from decimal import Decimal

SessionLocal = sessionmaker(bind=database.engine)
db = SessionLocal()

# Delete all transactions, orders, order items and logs
db.query(models.Transaction).delete()
db.query(models.Order).delete()
db.query(models.OrderItem).delete()
db.query(models.AdminLog).delete()

# Reset member balances (Keep members intact)
members = db.query(models.Member).all()
for m in members:
    m.cash_wallet = Decimal('0')
    m.shopping_wallet = Decimal('0')
    m.crypto_wallet = Decimal('0')
    m.accumulated_sales = Decimal('0')
    m.accumulated_income = Decimal('0')
    m.telox_coins = Decimal('0')
    m.accumulated_points = Decimal('0')
    m.current_cycle_income = Decimal('0')
    m.highest_purchase = Decimal('0')
    m.left_leg_volume = Decimal('0')
    m.right_leg_volume = Decimal('0')

db.commit()
print('SUCCESS: All transactions and balances purged. Members preserved.')
