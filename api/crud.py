from sqlalchemy.orm import Session
from typing import Tuple
import models, schemas, auth, re
from uuid import UUID

def get_member_by_email(db: Session, email: str):
    return db.query(models.Member).filter(models.Member.email == email).first()

def get_member_by_email_or_id(db: Session, identifier: str):
    # Try email first, then telox_id, then username
    member = db.query(models.Member).filter(models.Member.email == identifier).first()
    if not member:
        member = db.query(models.Member).filter(models.Member.telox_id == identifier).first()
    if not member:
        member = db.query(models.Member).filter(models.Member.username == identifier).first()
    return member

def get_member_by_id(db: Session, member_id: UUID):
    return db.query(models.Member).filter(models.Member.id == member_id).first()

def get_placed_children(db: Session, member_id: UUID):
    return db.query(models.Member).filter(models.Member.parent_id == member_id).all()

def create_member(db: Session, member: schemas.MemberCreate):
    hashed_password = auth.get_password_hash(member.password)

    while True:
        alt_id = auth.generate_alt_id()
        if not db.query(models.Member).filter(models.Member.telox_id == alt_id).first():
            break

    # Use requested username if provided, otherwise generate one
    requested_username = getattr(member, 'username', None)
    if requested_username:
        username = requested_username.strip()
        if db.query(models.Member).filter(models.Member.username == username).first():
            raise ValueError("This username is already taken by another user.")
    else:
        # Generate unique username based on full_name
        base_username = ""
        if member.full_name:
            name_cleaned = " ".join(member.full_name.strip().split())
            base_username = name_cleaned.replace(" ", "_")
            base_username = re.sub(r'[^a-zA-Z0-9_]', '', base_username)

        if not base_username or len(base_username) < 4:
            email_prefix = member.email.split('@')[0] if member.email else ""
            clean_email = re.sub(r'[^a-zA-Z0-9_]', '', email_prefix)
            if len(clean_email) >= 4:
                base_username = clean_email
            else:
                base_username = f"user_{alt_id}"

        username = base_username
        suffix = 1
        while db.query(models.Member).filter(models.Member.username == username).first():
            username = f"{base_username}_{suffix}"
            suffix += 1

    def lookup_m(val, field_name=""):
        if not val: return None
        if isinstance(val, UUID): return val
        if isinstance(val, str): val = val.strip()
        
        try:
            parsed_uuid = UUID(val)
            m = db.query(models.Member).filter(models.Member.id == parsed_uuid).first()
            if not m and field_name: raise ValueError(f"Invalid {field_name}: '{val}' not found")
            return m.id if m else None
        except ValueError:
            pass
            
        m = db.query(models.Member).filter(
            (models.Member.email.ilike(val)) | 
            (models.Member.telox_id.ilike(val)) |
            (models.Member.username.ilike(val))
        ).first()
        if not m and field_name:
            raise ValueError(f"Invalid {field_name}: '{val}' not found")
        return m.id if m else None

    # Manual placement logic: strictly use provided IDs
    sponsor_id = lookup_m(member.sponsor_id, "Sponsor ID")
    parent_id = lookup_m(member.parent_id, "Parent ID")
    upline_id = lookup_m(member.upline_id, "Upline ID")
    placement_id = lookup_m(member.placement_id, "Placement ID")
    position = member.position

    # Fallback: if parent/placement/upline are missing but we have a parent_id in one of the fields,
    # consolidate them to ensure the tree structure is maintainable.
    if not parent_id:
        parent_id = placement_id or upline_id
    if not upline_id:
        upline_id = parent_id
    if not placement_id:
        placement_id = parent_id

    # Special Case: Root member fallback if no parent is provided (e.g. the very first member)
    if not parent_id:
        top = db.query(models.Member).filter(models.Member.email == "admin@teloxlife.com").first()
        if top:
            parent_id = top.id
            upline_id = top.id
            placement_id = top.id

    db_member = models.Member(
        email=member.email,
        hashed_password=hashed_password,
        telox_id=alt_id,
        username=username,
        username_updates=0,
        sponsor_id=sponsor_id,
        parent_id=parent_id,
        upline_id=upline_id,
        placement_id=placement_id,
        position=position,
        full_name=member.full_name,
        country=member.country,
        phone=member.phone,
        shipping_address=member.shipping_address,
        street=member.street,
        street2=member.street2,
        city=member.city,
        state=member.state,
        zip_code=member.zip_code,
        trc20_address=member.trc20_address,
        erc20_address=member.erc20_address,
        bep20_address=member.bep20_address,
        center=member.center,
        branch=member.branch
    )

    db.add(db_member)
    db.commit()
    db.refresh(db_member)
    return db_member

def is_admin(member: models.Member):
    return member.email in ["admin@intellibourne.com", "branfordross@gmail.com", "usazeus1@gmail.com", "admin@teloxlife.com"]
