import os, sys
sys.path.insert(0, '/var/www/teloxlife/api')
from database import SessionLocal, engine
import models
import auth

# Create tables for new models if they don't exist
models.Base.metadata.create_all(bind=engine, tables=[
    models.SupplyChainSupplier.__table__,
    models.SupplyChainAllocation.__table__
])

db = SessionLocal()

# Check if SupplierOne already exists
existing = db.query(models.SupplyChainSupplier).filter(models.SupplyChainSupplier.username == 'SupplierOne').first()
if existing:
    print(f"SupplierOne already exists (id={existing.id})")
else:
    pw_hash = auth.get_password_hash('Western90006')
    supplier = models.SupplyChainSupplier(
        username='SupplierOne',
        password_hash=pw_hash,
        company_name='SupplierOne',
        is_active=True
    )
    db.add(supplier)
    db.commit()
    print(f"SupplierOne created (id={supplier.id})")

# Verify
s = db.query(models.SupplyChainSupplier).filter(models.SupplyChainSupplier.username == 'SupplierOne').first()
if s:
    print(f"Username: {s.username}")
    print(f"Company: {s.company_name}")
    print(f"Active: {s.is_active}")
    print(f"Password verify: {auth.verify_password('Western90006', s.password_hash)}")
db.close()
