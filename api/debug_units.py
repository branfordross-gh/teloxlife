
import models, database
from sqlalchemy.orm import sessionmaker
import math

SessionLocal = sessionmaker(bind=database.engine)
db = SessionLocal()

members = db.query(models.Member).all()
total_sales = sum(float(m.accumulated_sales) for m in members)
print(f"DEBUG - Total Accumulated Sales: {total_sales}")

# Calculate units based on guide: 1 unit = $500 sales (floored)
total_units = 0
for m in members:
    m_units = math.floor(float(m.accumulated_sales) / 500)
    print(f"DEBUG - {m.email}: Sales={m.accumulated_sales}, Units={m_units}")
    total_units += m_units

print(f"DEBUG - Calculated Total System Units (floored per member): {total_units}")
print(f"DEBUG - Formula Denominator (Total System Units + 100): {total_units + 100}")

db.close()
