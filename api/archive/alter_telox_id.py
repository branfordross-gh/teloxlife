import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database import engine
from sqlalchemy import text

with engine.connect() as conn:
    try:
        conn.execute(text("ALTER TABLE members ALTER COLUMN telox_id TYPE VARCHAR(50);"))
        conn.commit()
        print("telox_id length increased.")
    except Exception as e:
        print(e)
