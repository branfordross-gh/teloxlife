import os
import sys
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(os.path.join(os.path.dirname(__file__)))

import models
import schemas
from main import checkout, admin_update_order

# Create in-memory SQLite DB
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def setup_db():
    models.Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    # 1. Create a Center Head
    center_head = models.Member(
        email="centerhead@teloxlife.com",
        hashed_password="hash",
        telox_id="CNTRHD",
        full_name="Center Head",
        is_active=True,
        center="USA Center",
        is_center_role=True,
        cash_wallet=Decimal("0.00"),
        crypto_wallet=Decimal("0.000000"),
        accumulated_income=Decimal("0.00")
    )
    db.add(center_head)
    
    # 2. Create a Member
    member = models.Member(
        email="member@teloxlife.com",
        hashed_password="hash",
        telox_id="MBR001",
        full_name="Test Member",
        is_active=True,
        center="USA Center",
        cash_wallet=Decimal("5000.00"),     # Cash balance
        crypto_wallet=Decimal("3000.000000"),  # USDT balance
        accumulated_income=Decimal("0.00")
    )
    db.add(member)
    
    # 3. Create Products
    p1 = models.Product(id=1, name_en="Product A", name_ko="제품 A", description="Desc A", price=Decimal("1000.00"), m_volume=Decimal("1.00"))
    p2 = models.Product(id=2, name_en="Product B", name_ko="제품 B", description="Desc B", price=Decimal("2000.00"), m_volume=Decimal("2.00"))
    db.add(p1)
    db.add(p2)
    
    db.commit()
    db.close()

def run_tests():
    setup_db()
    db = TestingSessionLocal()
    
    member = db.query(models.Member).filter(models.Member.email == "member@teloxlife.com").first()
    center_head = db.query(models.Member).filter(models.Member.email == "centerhead@teloxlife.com").first()
    
    print("=== SCENARIO 1: Checkout using Cash Wallet Only (15% fee, Auto-Complete) ===")
    # Total order = $1000. Cash portion = $1000. Fee = $150. Total deduction = $1150.
    req = schemas.CheckoutRequest(
        items=[schemas.CartItem(product_id=1, quantity=1)],
        pay_cash_wallet=1000.0,
        pay_usdt_wallet=0.0,
        pay_new_money=0.0
    )
    
    initial_cash = member.cash_wallet
    initial_center_cash = center_head.cash_wallet
    
    res = checkout(req, db, current_user=member)
    
    db.refresh(member)
    db.refresh(center_head)
    
    print(f"Order Status: {res['status']}")
    print(f"Member Cash Wallet: {initial_cash} -> {member.cash_wallet} (Deducted: {initial_cash - member.cash_wallet})")
    print(f"Center Head Cash Wallet: {initial_center_cash} -> {center_head.cash_wallet} (Credited: {center_head.cash_wallet - initial_center_cash})")
    
    assert res['status'] == "COMPLETED"
    assert member.cash_wallet == Decimal("3850.00") # 5000 - 1150
    assert center_head.cash_wallet == Decimal("50.00") # 5% of 1000
    print("Scenario 1 Passed!\n")

    print("=== SCENARIO 2: Checkout using USDT Wallet Only (5% fee, Auto-Complete) ===")
    # Total order = $1000. USDT portion = $1000. Fee = $50. Total deduction = $1050.
    req = schemas.CheckoutRequest(
        items=[schemas.CartItem(product_id=1, quantity=1)],
        pay_cash_wallet=0.0,
        pay_usdt_wallet=1000.0,
        pay_new_money=0.0
    )
    
    initial_usdt = member.crypto_wallet
    initial_center_cash = center_head.cash_wallet
    
    res = checkout(req, db, current_user=member)
    
    db.refresh(member)
    db.refresh(center_head)
    
    print(f"Order Status: {res['status']}")
    print(f"Member USDT Wallet: {initial_usdt} -> {member.crypto_wallet} (Deducted: {initial_usdt - member.crypto_wallet})")
    print(f"Center Head Cash Wallet: {initial_center_cash} -> {center_head.cash_wallet} (Credited: {center_head.cash_wallet - initial_center_cash})")
    
    assert res['status'] == "COMPLETED"
    assert member.crypto_wallet == Decimal("1950.00") # 3000 - 1050
    assert center_head.cash_wallet == Decimal("70.00") # 50 + 2% of 1000 (= 20)
    print("Scenario 2 Passed!\n")

    print("=== SCENARIO 3: Checkout using New Money Only (7% fee, PENDING status) ===")
    # Total order = $1000. New money portion = $1000. Fee = $70 (applied on Admin approval).
    req = schemas.CheckoutRequest(
        items=[schemas.CartItem(product_id=1, quantity=1)],
        pay_cash_wallet=0.0,
        pay_usdt_wallet=0.0,
        pay_new_money=1000.0
    )
    
    initial_cash = member.cash_wallet
    initial_usdt = member.crypto_wallet
    initial_center_cash = center_head.cash_wallet
    
    res = checkout(req, db, current_user=member)
    
    db.refresh(member)
    db.refresh(center_head)
    
    print(f"Order Status: {res['status']}")
    print(f"Member Cash Wallet: {member.cash_wallet} (Unchanged)")
    print(f"Member USDT Wallet: {member.crypto_wallet} (Unchanged)")
    print(f"Center Head Cash Wallet: {center_head.cash_wallet} (Unchanged)")
    
    assert res['status'] == "PENDING"
    assert member.cash_wallet == initial_cash
    assert member.crypto_wallet == initial_usdt
    assert center_head.cash_wallet == initial_center_cash
    
    order_id = res['id']
    print("Scenario 3 Checkout Passed!\n")

    print("=== SCENARIO 4: Admin Approving Scenario 3 Order (Credits Center Head 2% Fee) ===")
    admin_user = models.Member(is_admin=True, email="admin@teloxlife.com")
    
    admin_update_order(order_id, schemas.OrderUpdate(status="COMPLETED"), db, current_user=admin_user)
    
    db.refresh(member)
    db.refresh(center_head)
    
    print(f"Member Cash Wallet: {member.cash_wallet} (Unchanged)")
    print(f"Center Head Cash Wallet: {initial_center_cash} -> {center_head.cash_wallet} (Credited: {center_head.cash_wallet - initial_center_cash})")
    
    # Center Head gets 2% Center Fee for New Money = $20.00
    assert center_head.cash_wallet == Decimal("90.00") # 70 + 20
    print("Scenario 4 Admin Approval Passed!\n")

    print("=== SCENARIO 5: Checkout Mixed (USDT + New Money) & Reversal/Cancel ===")
    # Total order = $2000. USDT portion = $1000 (fee = $50). New money = $1000 (fee = $70).
    # Immediate deduction from USDT wallet = $1050. Status = PENDING.
    req = schemas.CheckoutRequest(
        items=[schemas.CartItem(product_id=2, quantity=1)], # $2000 product
        pay_cash_wallet=0.0,
        pay_usdt_wallet=1000.0,
        pay_new_money=1000.0
    )
    
    initial_usdt = member.crypto_wallet
    initial_center_cash = center_head.cash_wallet
    
    res = checkout(req, db, current_user=member)
    
    db.refresh(member)
    db.refresh(center_head)
    
    print(f"Order Status: {res['status']}")
    print(f"Member USDT Wallet: {initial_usdt} -> {member.crypto_wallet} (Deducted: {initial_usdt - member.crypto_wallet})")
    print(f"Center Head Cash Wallet: {initial_center_cash} -> {center_head.cash_wallet} (Credited: {center_head.cash_wallet - initial_center_cash})")
    
    assert res['status'] == "PENDING"
    assert member.crypto_wallet == Decimal("900.00") # 1950 - 1050
    assert center_head.cash_wallet == Decimal("110.00") # 90 + 20 (USDT 2% Center fee)
    
    mixed_order_id = res['id']
    
    # Approve mixed order first to make it COMPLETED
    admin_update_order(mixed_order_id, schemas.OrderUpdate(status="COMPLETED"), db, current_user=admin_user)
    db.refresh(member)
    db.refresh(center_head)
    print(f"After Admin Approval - Center Head Cash Wallet: {center_head.cash_wallet}")
    assert center_head.cash_wallet == Decimal("130.00") # 110 + 20 (New Money 2% Center fee)
    
    # Cancel mixed order -> reverses AGENT_FEE_INCOME and refunds USDT wallet!
    print("Cancelling the mixed order...")
    admin_update_order(mixed_order_id, schemas.OrderUpdate(status="CANCELLED"), db, current_user=admin_user)
    db.refresh(member)
    db.refresh(center_head)
    
    print(f"After Cancellation - Member USDT Wallet: {member.crypto_wallet}")
    print(f"After Cancellation - Center Head Cash Wallet: {center_head.cash_wallet}")
    
    assert member.crypto_wallet == Decimal("1950.00") # Refunded $1050
    assert center_head.cash_wallet == Decimal("90.00") # Center Head fees for this order ($20 + $20 = $40) fully reversed!
    print("Scenario 5 Mixed & Reversal Passed!\n")

    print("ALL TEST SCENARIOS PASSED SUCCESSFULLY!")
    db.close()

if __name__ == "__main__":
    run_tests()
