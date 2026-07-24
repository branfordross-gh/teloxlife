import os
import sys

sys.path.append(os.path.join(os.getcwd(), 'api'))

from sqlalchemy.orm import sessionmaker
import models
from database import engine

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

print("Starting complete purge...")

# Delete dependent records
db.query(models.Transaction).delete()
db.query(models.OrderItem).delete()
db.query(models.Order).delete()
db.query(models.PayoutRequest).delete()
db.query(models.Notification).delete()
db.query(models.AdminLog).delete()
db.query(models.EmailVerification).delete()

# Get admins
admins = ["usazeus1@gmail.com", "admin@teloxlife.com", "branfordross@gmail.com"]

# Update foreign keys to None so we don't violate constraints when deleting
db.query(models.Member).update({
    "parent_id": None,
    "sponsor_id": None,
    "upline_id": None,
    "placement_id": None
}, synchronize_session=False)
db.commit()

# Delete non-admin members
deleted_members = db.query(models.Member).filter(models.Member.email.not_in(admins)).delete(synchronize_session=False)

# Reset admins
db.query(models.Member).filter(models.Member.email.in_(admins)).update({
    "cash_wallet": 0,
    "crypto_wallet": 0,
    "telox_coins": 0,
    "accumulated_points": 0,
    "accumulated_sales": 0,
    "accumulated_income": 0,
    "left_leg_volume": 0,
    "right_leg_volume": 0,
    "highest_purchase": 0,
    "current_cycle_income": 0,
    "rank": "General",
    "position": None,
    "center": None,
    "branch": None
}, synchronize_session=False)

db.commit()
print(f"Purged successfully! Deleted {deleted_members} members. 3 Admin members remain with 0 balances.")
db.close()
