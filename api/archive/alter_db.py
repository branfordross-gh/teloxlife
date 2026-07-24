import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database import engine
from sqlalchemy import text

with engine.begin() as conn:
    try:
        conn.execute(text("ALTER TABLE email_verifications DROP COLUMN IF EXISTS code;"))
        print("Column 'code' dropped.")
    except Exception as e:
        print(f"Dropping 'code' failed: {e}")
