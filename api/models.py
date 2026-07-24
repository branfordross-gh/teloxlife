import uuid
from sqlalchemy import Column, String, Boolean, Numeric, DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from database import Base

class Member(Base):
    __tablename__ = "members"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=True)
    sponsor_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=True)
    upline_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=True)
    placement_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=True)
    position = Column(String(10), nullable=True)
    rank = Column(String(50), default="General")
    is_active = Column(Boolean, default=False)
    telox_id = Column(String(50), unique=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=True)
    username_updates = Column(Integer, default=0)
    full_name = Column(String(255), nullable=True)
    status = Column(String(20), default="active")
    is_admin = Column(Boolean, default=False)

    country = Column(String(100), nullable=True)
    phone = Column(String(50), nullable=True)
    shipping_address = Column(String, nullable=True)
    street = Column(String(255), nullable=True)
    street2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    zip_code = Column(String(20), nullable=True)
    email_verified = Column(Boolean, default=False)
    trc20_address = Column(String(255), nullable=True)
    erc20_address = Column(String(255), nullable=True)
    bep20_address = Column(String(255), nullable=True)
    center = Column(String(100), nullable=True)
    branch = Column(String(100), nullable=True)
    is_center_role = Column(Boolean, default=False)
    is_branch_role = Column(Boolean, default=False)
    thumbnail_url = Column(String, nullable=True)

    cash_wallet = Column(Numeric(15, 2), default=0.00)
    crypto_wallet = Column(Numeric(20, 6), default=0.000000)
    usdt_wallet_address = Column(String(100), nullable=True)
    usdt_deposit_address = Column(String(100), nullable=True)
    usdt_derivation_index = Column(Integer, nullable=True)
    usdt_wallet_status = Column(String(20), default="none")

    accumulated_sales = Column(Numeric(15, 2), default=0.00)
    accumulated_income = Column(Numeric(15, 2), default=0.00)
    telox_coins = Column(Numeric(18, 2), default=0.00)
    accumulated_points = Column(Numeric(18, 2), default=0.00)

    left_leg_volume = Column(Numeric(15, 2), default=0.00)
    right_leg_volume = Column(Numeric(15, 2), default=0.00)

    highest_purchase = Column(Numeric(15, 2), default=0.00)
    current_cycle_income = Column(Numeric(15, 2), default=0.00)
    current_cycle_sales = Column(Numeric(15, 2), default=0.00)
    is_frozen = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    parent = relationship("Member", remote_side=[id], foreign_keys=[parent_id], backref="children")

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name_en = Column(String(255))
    name_ko = Column(String(255))
    description = Column(String)
    price = Column(Numeric(10, 2))
    m_volume = Column(Numeric(10, 2))
    image_url = Column(String, nullable=True)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("members.id"))
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=True)
    tx_type = Column(String(50))
    amount = Column(Numeric(15, 2))
    currency = Column(String(10), default="USD")
    description = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    member = relationship("Member", backref="transactions")
    order = relationship("Order", backref="related_transactions")

class EmailVerification(Base):
    __tablename__ = "email_verifications"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False)
    verification_code = Column(String(6), nullable=False)
    purpose = Column(String(20), nullable=False, default="RESET")
    expires_at = Column(DateTime(timezone=True))
    is_used = Column(Boolean, default=False)

class AdminLog(Base):
    __tablename__ = "admin_logs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    admin_id = Column(UUID(as_uuid=True), ForeignKey("members.id"))
    target_type = Column(String(50))
    target_id = Column(String(50))
    action = Column(String(50))
    old_value = Column(String)
    new_value = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Order(Base):
    __tablename__ = "orders"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=False)
    total_amount = Column(Numeric(15, 2), nullable=False)
    points_earned = Column(Numeric(15, 2), default=0.00)
    status = Column(String(20), default="PENDING")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    member = relationship("Member", backref="orders")

    # Payment Breakdown Fields
    pay_new_money = Column(Numeric(15, 2), default=0.00)
    pay_cash_wallet = Column(Numeric(15, 2), default=0.00)
    pay_usdt_wallet = Column(Numeric(15, 2), default=0.00)
    fee_new_money = Column(Numeric(15, 2), default=0.00)
    fee_cash_wallet = Column(Numeric(15, 2), default=0.00)
    fee_usdt_wallet = Column(Numeric(15, 2), default=0.00)


class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Numeric(10, 2))
    subtotal = Column(Numeric(15, 2))
    order = relationship("Order", backref="items")
    product = relationship("Product")

class PayoutRequest(Base):
    __tablename__ = "payout_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    status = Column(String(20), default="PENDING")
    requested_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    admin_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=True)
    notes = Column(String, nullable=True)

    member = relationship("Member", backref="payout_requests", foreign_keys=[member_id])

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=False)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    member = relationship("Member", backref="notifications")

class EmailAccount(Base):
    __tablename__ = "email_accounts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=False, unique=True)
    email_address = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    status = Column(String(20), default="PENDING")
    quota_mb = Column(Integer, default=1024)
    used_mb = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_at = Column(DateTime(timezone=True), nullable=True)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=True)
    
    member = relationship("Member", backref="email_account", foreign_keys=[member_id])
    approver = relationship("Member", foreign_keys=[approved_by])

class EmailRequest(Base):
    __tablename__ = "email_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=False)
    requested_address = Column(String(255), nullable=False)
    status = Column(String(20), default="PENDING")
    reason = Column(Text, nullable=True)
    admin_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=True)
    
    member = relationship("Member", backref="email_requests", foreign_keys=[member_id])
    reviewer = relationship("Member", foreign_keys=[reviewed_by])

class EmailMessage(Base):
    __tablename__ = "email_messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id = Column(UUID(as_uuid=True), ForeignKey("email_accounts.id"), nullable=False, index=True)
    message_id = Column(String(255), unique=True, nullable=False, index=True)
    folder = Column(String(50), default="INBOX")
    subject = Column(String(500), nullable=True)
    from_address = Column(String(255), nullable=False)
    to_addresses = Column(Text, nullable=False)
    cc_addresses = Column(Text, nullable=True)
    body_text = Column(Text, nullable=True)
    body_html = Column(Text, nullable=True)
    is_read = Column(Boolean, default=False)
    is_flagged = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    has_attachments = Column(Boolean, default=False)
    size_bytes = Column(Integer, default=0)
    received_at = Column(DateTime(timezone=True), server_default=func.now())
    sent_at = Column(DateTime(timezone=True), nullable=True)
    
    account = relationship("EmailAccount", backref="messages")


class UsdtTransaction(Base):
    __tablename__ = "usdt_transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    member_id = Column(UUID(as_uuid=True), ForeignKey("members.id"), nullable=False)
    tx_type = Column(String(20), nullable=False)
    amount = Column(Numeric(20, 6), nullable=False)
    fee = Column(Numeric(20, 6), default=0.000000)
    status = Column(String(20), default="pending")
    tx_hash = Column(String(255), nullable=True)
    to_address = Column(String(100), nullable=True)
    from_address = Column(String(100), nullable=True)
    description = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    member = relationship("Member", backref="usdt_transactions")
