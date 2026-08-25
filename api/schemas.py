from pydantic import BaseModel, EmailStr
from typing import Optional, List, Union
from uuid import UUID
from datetime import datetime

class MemberBase(BaseModel):
    email: EmailStr

class MemberCreate(MemberBase):
    password: str
    full_name: Optional[str] = None
    username: Optional[str] = None
    sponsor_username: Optional[str] = None
    upline_username: Optional[str] = None
    phone_code: Optional[str] = None
    phone_number: Optional[str] = None
    country: Optional[str] = None
    phone: Optional[str] = None
    shipping_address: Optional[str] = None
    street: Optional[str] = None
    street2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    trc20_address: Optional[str] = None
    erc20_address: Optional[str] = None
    bep20_address: Optional[str] = None
    center: Optional[str] = None
    branch: Optional[str] = None
    parent_id: Optional[Union[UUID, str]] = None
    sponsor_id: Optional[Union[UUID, str]] = None
    upline_id: Optional[Union[UUID, str]] = None
    placement_id: Optional[Union[UUID, str]] = None
    position: Optional[str] = None # 'LEFT' or 'RIGHT'
    usdt_wallet_address: Optional[str] = None
    thumbnail_url: Optional[str] = None
    verification_code: Optional[str] = None

class MemberResponse(MemberBase):
    id: UUID
    rank: str
    is_active: bool
    telox_id: Optional[str] = None
    cash_wallet: float
    crypto_wallet: float = 0.0
    usdt_deposit_address: Optional[str] = None
    accumulated_sales: float
    accumulated_income: float
    usdt_wallet_address: Optional[str] = None
    usdt_wallet_status: Optional[str] = None
    usdt_wallet_network: Optional[str] = None
    usdt_bep20_wallet_address: Optional[str] = None
    usdt_bep20_deposit_address: Optional[str] = None
    usdt_bep20_derivation_index: Optional[int] = None
    usdt_bep20_wallet_status: Optional[str] = None
    telox_coins: float
    accumulated_points: float
    left_leg_volume: float
    right_leg_volume: float
    full_name: Optional[str] = None
    country: Optional[str] = None
    phone: Optional[str] = None
    shipping_address: Optional[str] = None
    street: Optional[str] = None
    street2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    email_verified: bool = False
    trc20_address: Optional[str] = None
    erc20_address: Optional[str] = None
    bep20_address: Optional[str] = None
    center: Optional[str] = None
    branch: Optional[str] = None
    parent_id: Optional[UUID] = None
    parent_telox_id: Optional[str] = None
    position: Optional[str] = None
    status: str = "active"
    is_admin: bool = False
    is_center_role: bool = False
    is_branch_role: bool = False
    thumbnail_url: Optional[str] = None
    username: Optional[str] = None
    username_updates: int = 0
    is_frozen: bool = False
    created_at: datetime
    class Config:
        from_attributes = True

class LoginRequest(BaseModel):
    identifier: str # Can be email or TeloX ID
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

class EmailVerificationCreate(BaseModel):
    email: EmailStr
    purpose: str

class EmailVerificationConfirm(BaseModel):
    email: EmailStr
    verification_code: str
    purpose: str
    password: str
    sponsor_id: Optional[UUID] = None

# ---- Shopping Cart & Orders ----

class CartItem(BaseModel):
    product_id: int
    quantity: int = 1

class CheckoutRequest(BaseModel):
    items: List[CartItem]
    payment_method: Optional[str] = "EXTERNAL" # "EXTERNAL" or "WALLET"
    pay_new_money: Optional[float] = 0.0
    pay_cash_wallet: Optional[float] = 0.0
    pay_usdt_wallet: Optional[float] = 0.0
    # Wallet address the member will send USDT from (TRC-20 / BEP-20), used to
    # identify the deposit on-chain and auto-complete the order.
    external_from_address: Optional[str] = None

class NewBalanceInfo(BaseModel):
    cash_wallet: float
    rank: str

class OrderItemResponse(BaseModel):
    product_id: int
    product_name: str = ""
    quantity: int
    unit_price: float
    subtotal: float

class OrderResponse(BaseModel):
    id: UUID
    total_amount: float
    points_earned: float
    status: str
    created_at: datetime
    items: List[OrderItemResponse] = []
    new_balance: Optional[NewBalanceInfo] = None
    pay_new_money: Optional[float] = 0.0
    pay_cash_wallet: Optional[float] = 0.0
    pay_usdt_wallet: Optional[float] = 0.0
    fee_new_money: Optional[float] = 0.0
    fee_cash_wallet: Optional[float] = 0.0
    fee_usdt_wallet: Optional[float] = 0.0
    class Config:
        from_attributes = True

class TransactionResponse(BaseModel):
    id: UUID
    tx_type: str
    amount: float
    currency: str = "USD"
    description: str = ""
    created_at: datetime
    class Config:
        from_attributes = True

class MemberUpdate(BaseModel):
    full_name: Optional[str] = None
    username: Optional[str] = None
    status: Optional[str] = None
    cash_wallet: Optional[float] = None
    rank: Optional[str] = None
    accumulated_sales: Optional[float] = None
    accumulated_income: Optional[float] = None
    left_leg_volume: Optional[float] = None
    right_leg_volume: Optional[float] = None
    country: Optional[str] = None
    phone: Optional[str] = None
    shipping_address: Optional[str] = None
    street: Optional[str] = None
    street2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    usdt_wallet_address: Optional[str] = None
    usdt_wallet_network: Optional[str] = None
    usdt_bep20_wallet_address: Optional[str] = None
    usdt_bep20_deposit_address: Optional[str] = None
    usdt_bep20_derivation_index: Optional[int] = None
    trc20_address: Optional[str] = None
    erc20_address: Optional[str] = None
    bep20_address: Optional[str] = None
    center: Optional[str] = None
    branch: Optional[str] = None
    parent_id: Optional[Union[UUID, str]] = None
    sponsor_id: Optional[Union[UUID, str]] = None
    upline_id: Optional[Union[UUID, str]] = None
    placement_id: Optional[Union[UUID, str]] = None
    position: Optional[str] = None
    is_center_role: Optional[bool] = None
    is_branch_role: Optional[bool] = None
    thumbnail_url: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None

class TransactionUpdate(BaseModel):
    amount: float
    description: str

class PlacementUpdate(BaseModel):
    parent_id: UUID
    position: str
class OrderUpdate(BaseModel):
    status: str

class ProductCreate(BaseModel):
    name_en: str
    name_ko: Optional[str] = None
    description: Optional[str] = None
    price: float
    m_volume: Optional[float] = 0

class ProductUpdate(BaseModel):
    name_en: Optional[str] = None
    name_ko: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    m_volume: Optional[float] = None

# ---- Email System ----

class EmailRequestCreate(BaseModel):
    requested_address: str  # prefix before @teloxlife.com
    reason: Optional[str] = None

class EmailRequestResponse(BaseModel):
    id: UUID
    member_id: UUID
    requested_address: str
    status: str  # PENDING, APPROVED, REJECTED
    reason: Optional[str] = None
    admin_notes: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[UUID] = None
    member_name: Optional[str] = None
    member_telox_id: Optional[str] = None
    member_email: Optional[str] = None
    class Config:
        from_attributes = True

class EmailRequestReview(BaseModel):
    status: str  # APPROVED or REJECTED
    admin_notes: Optional[str] = None

class EmailAccountResponse(BaseModel):
    id: UUID
    member_id: UUID
    email_address: str
    status: str  # PENDING, ACTIVE, SUSPENDED, REVOKED
    quota_mb: int
    used_mb: int
    created_at: datetime
    approved_at: Optional[datetime] = None
    approved_by: Optional[UUID] = None
    member_name: Optional[str] = None
    member_telox_id: Optional[str] = None
    member_email: Optional[str] = None
    class Config:
        from_attributes = True

class EmailAccountUpdate(BaseModel):
    status: Optional[str] = None  # ACTIVE, SUSPENDED, REVOKED
    quota_mb: Optional[int] = None

class EmailMessageCreate(BaseModel):
    to: List[EmailStr]
    cc: Optional[List[EmailStr]] = None
    subject: str
    body_text: Optional[str] = None
    body_html: Optional[str] = None
    attachments: Optional[List[dict]] = None

class EmailMessageResponse(BaseModel):
    id: UUID
    account_id: UUID
    message_id: str
    folder: str
    subject: Optional[str] = None
    from_address: str
    to_addresses: str  # JSON array
    cc_addresses: Optional[str] = None
    body_text: Optional[str] = None
    body_html: Optional[str] = None
    is_read: bool
    is_flagged: bool
    is_deleted: bool
    has_attachments: bool
    size_bytes: int
    received_at: datetime
    sent_at: Optional[datetime] = None
    class Config:
        from_attributes = True

class EmailFolderUpdate(BaseModel):
    folder: str  # INBOX, SENT, DRAFTS, TRASH, JUNK

class EmailReadUpdate(BaseModel):
    is_read: bool

class EmailFlagUpdate(BaseModel):
    is_flagged: bool

class WebmailSyncResponse(BaseModel):
    messages: List[EmailMessageResponse]
    total: int
    unread_count: int
    folder: str
    page: int
    page_size: int
