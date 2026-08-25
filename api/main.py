from uuid import UUID
import secrets
from typing import List, Optional
from sqlalchemy import func, and_, or_
from fastapi import FastAPI, Depends, HTTPException, Body, Request, UploadFile, File
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from usdt_wallet import (usdt_router, start_background_sync, CORPORATE_WALLET_ADDRESS,
                         WALLET_ISSUANCE_TOTAL)
from usdt_wallet import usdt_maintenance_active, usdt_maintenance_guard
import database, models, schemas, crud, auth, telox_logic as logic, storage
import os, shutil, uuid

from decimal import Decimal
from datetime import datetime, timedelta, timezone
import pytz

app = FastAPI(title="TeloxLife API")
app.include_router(usdt_router)
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "html")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
app.mount("/uploads", StaticFiles(directory=os.path.join(FRONTEND_DIR, "uploads")), name="uploads")

@app.on_event("startup")
def on_startup():
    models.Base.metadata.create_all(bind=database.engine)
    
    # Run auto-migrations for new order payment breakdown fields
    from sqlalchemy import text
    with database.engine.connect() as conn:
        for col, col_type in [
            ("pay_new_money", "NUMERIC(15, 2) DEFAULT 0.00"),
            ("pay_cash_wallet", "NUMERIC(15, 2) DEFAULT 0.00"),
            ("pay_usdt_wallet", "NUMERIC(15, 2) DEFAULT 0.00"),
            ("fee_new_money", "NUMERIC(15, 2) DEFAULT 0.00"),
            ("fee_cash_wallet", "NUMERIC(15, 2) DEFAULT 0.00"),
            ("fee_usdt_wallet", "NUMERIC(15, 2) DEFAULT 0.00"),
        ]:
            try:
                conn.execute(text(f"ALTER TABLE orders ADD COLUMN IF NOT EXISTS {col} {col_type}"))
                conn.commit()
            except Exception as e:
                print(f"Error adding order column {col}: {e}")

    start_background_sync()

    # Periodic rank re-evaluation: promotes Generals with 5+ sponsoring whose
    # downline has grown past the threshold since their last purchase
    import threading
    threading.Thread(
        target=logic.periodic_rank_recheck_loop,
        args=(database.get_db,),
        daemon=True
    ).start()

def get_pst_now():
    """Returns current time in US Pacific Standard Time."""
    pst = pytz.timezone('US/Pacific')
    return datetime.now(pst)

def get_pst_date():
    """Returns the date string (YYYY-MM-DD) for today in PST."""
    return get_pst_now().strftime('%Y-%m-%d')

def get_current_member(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    try:
        payload = auth.jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
    except auth.JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    email: str = payload.get("sub")
    if email is None: raise HTTPException(status_code=401, detail="Could not validate credentials")
    user = crud.get_member_by_email(db, email=email)
    if user is None: raise HTTPException(status_code=401, detail="Member not found")
    return user

@app.get("/", response_class=FileResponse)
def serve_index():
    return FileResponse(
        os.path.join(FRONTEND_DIR, "index.html"),
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"}
    )

@app.post("/api/auth/login")
def login(request: Request, credentials: schemas.LoginRequest, db: Session = Depends(database.get_db)):
    user = auth.authenticate_user(db, credentials.identifier, credentials.password)
    if not user:
        # Try @teloxlife.com email account login as a fallback
        email_account = db.query(models.EmailAccount).filter(
            models.EmailAccount.email_address == credentials.identifier,
            models.EmailAccount.status == "ACTIVE"
        ).first()
        if email_account and auth.verify_password(credentials.password, email_account.password_hash):
            member = db.query(models.Member).filter(models.Member.id == email_account.member_id).first()
            if member:
                token = auth.create_access_token(data={"sub": member.email})
                return {"access_token": token, "token_type": "bearer", "email_account": email_account.email_address}
        raise HTTPException(status_code=401, detail="Invalid credentials")
    db.add(models.MemberLog(
        member_id=user.id,
        action="LOGIN",
        detail=f"User logged in ({user.email})",
        ip_address=request.client.host if request.client else None,
        user_agent=(request.headers.get("user-agent") or "")[:250],
    ))
    db.commit()
    token = auth.create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}


@app.post("/api/webmail/login")
def webmail_login(credentials: schemas.LoginRequest, db: Session = Depends(database.get_db)):
    """Login for webmail - supports both member accounts and email accounts."""
    # First try email account login
    email_account = db.query(models.EmailAccount).filter(
        models.EmailAccount.email_address == credentials.identifier,
        models.EmailAccount.status == "ACTIVE"
    ).first()

    if email_account and auth.verify_password(credentials.password, email_account.password_hash):
        # Find the member who owns this email account
        member = db.query(models.Member).filter(models.Member.id == email_account.member_id).first()
        if member:
            token = auth.create_access_token(data={"sub": member.email})
            return {
                "access_token": token,
                "token_type": "bearer",
                "email_account": email_account.email_address
            }

    # Fall back to member login
    user = auth.authenticate_user(db, credentials.identifier, credentials.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = auth.create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/api/auth/me", response_model=schemas.MemberResponse)
def get_me(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    data = schemas.MemberResponse.model_validate(current_user)
    data.is_admin = crud.is_admin(current_user)
    return data

@app.post("/api/auth/send-verification")
def send_verification(req: schemas.EmailVerificationCreate, db: Session = Depends(database.get_db)):
    code = auth.generate_verification_code()
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    existing = db.query(models.EmailVerification).filter(models.EmailVerification.email == req.email, models.EmailVerification.purpose == req.purpose).first()
    if existing:
        existing.verification_code = code
        existing.expires_at = expires
        existing.is_used = False
    else:
        verification = models.EmailVerification(email=req.email, verification_code=code, purpose=req.purpose, expires_at=expires)
        db.add(verification)
    db.commit()
    from email_utils import send_email_verification
    from email_utils import send_email_verification
    send_email_verification(req.email, code)
    return {"message": "Verification code sent"}

@app.get("/api/auth/centers-branches")
def get_centers_branches(db: Session = Depends(database.get_db)):
    members = db.query(models.Member).all()
    centers = sorted(list(set(m.center for m in members if m.center)))
    branches = sorted(list(set(m.branch for m in members if m.branch)))
    if not centers:
        centers = ["BaldEagle", "Kingdom"]
    if not branches:
        branches = ["USA Branch"]
    return {"centers": centers, "branches": branches}

from pydantic import BaseModel

class PlaceholderRecoveryRequest(BaseModel):
    old_email: Optional[str] = None
    telox_id: Optional[str] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None
    new_email: str

class PlaceholderRecoveryConfirm(BaseModel):
    telox_id: Optional[str] = None
    old_email: Optional[str] = None
    new_email: str
    verification_code: str

@app.post("/api/auth/recover-placeholder-email")
def recover_placeholder_email(req: PlaceholderRecoveryRequest, db: Session = Depends(database.get_db)):
    old_email_val = req.old_email.strip().lower() if req.old_email else None
    telox_id_val = req.telox_id.strip() if req.telox_id else None
    full_name_val = req.full_name.strip().lower() if req.full_name else None
    
    import re
    req_phone = re.sub(r'\D', '', req.phone) if req.phone else None

    # Count provided
    provided = []
    if old_email_val: provided.append("old_email")
    if telox_id_val: provided.append("telox_id")
    if full_name_val: provided.append("full_name")
    if req_phone: provided.append("phone")

    if len(provided) < 2:
        raise HTTPException(status_code=400, detail="At least 2 identifying fields (Old Email, TeloX ID, Phone, or Full Name) must be provided")

    # Query candidate member
    member = None
    if old_email_val:
        member = db.query(models.Member).filter(models.Member.email == old_email_val).first()
    elif telox_id_val:
        member = db.query(models.Member).filter(models.Member.telox_id == telox_id_val).first()
    elif full_name_val:
        candidates = db.query(models.Member).filter(models.Member.full_name.ilike(full_name_val)).all()
        for cand in candidates:
            cand_phone = re.sub(r'\D', '', cand.phone or "")
            if cand_phone and req_phone and (req_phone in cand_phone or cand_phone in req_phone):
                member = cand
                break

    if not member:
        raise HTTPException(status_code=400, detail="Account details do not match or member not found")

    # Verify all provided fields match this member
    if old_email_val and member.email != old_email_val:
        raise HTTPException(status_code=400, detail="Account details do not match")
    if telox_id_val and member.telox_id != telox_id_val:
        raise HTTPException(status_code=400, detail="Account details do not match")
    if full_name_val and (member.full_name or "").strip().lower() != full_name_val:
        raise HTTPException(status_code=400, detail="Account details do not match")
    if req_phone:
        db_phone = re.sub(r'\D', '', member.phone or "")
        if not db_phone or req_phone not in db_phone and db_phone not in req_phone:
            raise HTTPException(status_code=400, detail="Account details do not match")

    existing_user = db.query(models.Member).filter(models.Member.email == req.new_email.strip().lower()).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="The new email address is already registered")

    code = auth.generate_verification_code()
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)

    existing_verify = db.query(models.EmailVerification).filter(
        models.EmailVerification.email == req.new_email.strip().lower(),
        models.EmailVerification.purpose == "EMAIL_RECOVERY"
    ).first()

    if existing_verify:
        existing_verify.verification_code = code
        existing_verify.expires_at = expires
        existing_verify.is_used = False
    else:
        verification = models.EmailVerification(
            email=req.new_email.strip().lower(),
            verification_code=code,
            purpose="EMAIL_RECOVERY",
            expires_at=expires
        )
        db.add(verification)

    db.commit()

    from email_utils import send_email_verification
    send_email_verification(req.new_email.strip().lower(), code)

    return {"message": "Verification code sent to new email"}

@app.post("/api/auth/confirm-placeholder-recovery")
def confirm_placeholder_recovery(req: PlaceholderRecoveryConfirm, db: Session = Depends(database.get_db)):
    member = None
    if req.telox_id:
        member = db.query(models.Member).filter(models.Member.telox_id == req.telox_id.strip()).first()
    elif req.old_email:
        member = db.query(models.Member).filter(models.Member.email == req.old_email.strip().lower()).first()
        
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    verify_rec = db.query(models.EmailVerification).filter(
        models.EmailVerification.email == req.new_email.strip().lower(),
        models.EmailVerification.purpose == "EMAIL_RECOVERY",
        models.EmailVerification.verification_code == req.verification_code.strip(),
        models.EmailVerification.is_used == False
    ).first()

    if not verify_rec or verify_rec.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired verification code")

    existing_user = db.query(models.Member).filter(models.Member.email == req.new_email.strip().lower()).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="The new email address is already registered")

    old_email = member.email
    member.email = req.new_email.strip().lower()
    member.email_verified = True

    verify_rec.is_used = True

    db.add(models.AdminLog(
        admin_id=member.id,
        target_type='MEMBER',
        target_id=str(member.id),
        action='RECOVER_EMAIL',
        old_value=old_email,
        new_value=member.email
    ))

    db.commit()
    return {"message": "Email updated successfully! You can now log in."}

@app.post("/api/auth/register", response_model=schemas.MemberResponse)
def register(member: schemas.MemberCreate, db: Session = Depends(database.get_db), req_obj: Request = None):
    token = None
    auth_header = req_obj.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]

    current_user = None
    if token:
        try:
            payload = auth.jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
            email = payload.get("sub")
            if email:
                current_user = crud.get_member_by_email(db, email=email)
        except: pass

    # 1. Validate custom username format and check uniqueness
    if member.username:
        username_val = member.username.strip()
        import re
        if not re.match(r'^[a-zA-Z0-9_]+$', username_val):
            raise HTTPException(status_code=400, detail="Username must be alphanumeric (letters, numbers, and underscores only).")
        if len(username_val) < 4:
            raise HTTPException(status_code=400, detail="Username must be 4 characters or longer.")
        existing_username = db.query(models.Member).filter(models.Member.username == username_val).first()
        if existing_username:
            raise HTTPException(status_code=400, detail="This username is already taken by another user. Please choose a different username.")
    else:
        raise HTTPException(status_code=400, detail="Username is required.")

    # Validate Email Uniqueness
    db_user = crud.get_member_by_email(db, email=member.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered. Please use a different email.")

    # 2. Check email code verification (only if NOT logged in)
    if not current_user:
        if not member.verification_code:
            raise HTTPException(status_code=400, detail="Verification code is required for registration.")
        verification = db.query(models.EmailVerification).filter(
            models.EmailVerification.email == member.email.strip().lower(),
            models.EmailVerification.verification_code == member.verification_code.strip(),
            models.EmailVerification.purpose == 'REGISTER',
            models.EmailVerification.is_used == False
        ).first()
        if not verification or verification.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Invalid or expired verification code. Please request a new code.")
        verification.is_used = True

    # 3. Resolve Sponsor Username to ID
    sponsor = None
    if member.sponsor_username:
        sponsor = db.query(models.Member).filter(models.Member.username.ilike(member.sponsor_username.strip())).first()
        if not sponsor:
            raise HTTPException(status_code=400, detail=f"Sponsor username '{member.sponsor_username}' not found. Please verify the sponsor username.")
        member.sponsor_id = str(sponsor.id)
    elif member.sponsor_id:
        sponsor = db.query(models.Member).filter(
            (models.Member.id == member.sponsor_id) | 
            (models.Member.email.ilike(str(member.sponsor_id))) |
            (models.Member.telox_id.ilike(str(member.sponsor_id)))
        ).first()
        if not sponsor:
            raise HTTPException(status_code=400, detail="Sponsor not found.")
    else:
        raise HTTPException(status_code=400, detail="Sponsor username is required.")

    # 4. Resolve Upline Username to ID
    upline = None
    if member.upline_username:
        upline = db.query(models.Member).filter(models.Member.username.ilike(member.upline_username.strip())).first()
        if not upline:
            raise HTTPException(status_code=400, detail=f"Upline username '{member.upline_username}' not found. Please verify the upline username.")
        member.parent_id = str(upline.id)
        member.upline_id = str(upline.id)
        member.placement_id = str(upline.id)
    elif member.parent_id:
        upline = db.query(models.Member).filter(
            (models.Member.id == member.parent_id) | 
            (models.Member.email.ilike(str(member.parent_id))) |
            (models.Member.telox_id.ilike(str(member.parent_id)))
        ).first()
        if not upline:
            raise HTTPException(status_code=400, detail="Upline member not found.")
    else:
        raise HTTPException(status_code=400, detail="Upline username is required.")

    # 5. Position and Leg verification
    if member.position:
        member.position = member.position.strip().upper()
        if member.position not in ["LEFT", "RIGHT"]:
            raise HTTPException(status_code=400, detail="Leg position must be 'LEFT' or 'RIGHT'.")
        
        # If we have an upline parent, check if that leg is already occupied
        if upline:
            existing_child = db.query(models.Member).filter(
                models.Member.parent_id == upline.id,
                models.Member.position == member.position
            ).first()
            if existing_child:
                raise HTTPException(status_code=400, detail=f"The {member.position.lower()} leg of the upline member '{upline.username or upline.email}' is already occupied. Please select the other leg or a different upline.")
    else:
        raise HTTPException(status_code=400, detail="Leg position (LEFT or RIGHT) is required.")

    # 6. Format phone number if phone_code and phone_number are provided
    if member.phone_code:
        if member.phone_number:
            member.phone = f"{member.phone_code.strip()} {member.phone_number.strip()}"
        else:
            member.phone = None

    is_admin = current_user and crud.is_admin(current_user)

    try:
        new_member = crud.create_member(db=db, member=member)
        if not current_user:
            new_member.email_verified = True
            db.commit()
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    try:
        if current_user:
            action = 'ADMIN_REGISTER' if is_admin else 'MEMBER_REGISTER'
            msg = f"Registered new member: {new_member.email}" if is_admin else f"Member {current_user.email} registered new downline: {new_member.email}"
            db.add(models.AdminLog(
                admin_id=current_user.id,
                target_type='MEMBER',
                target_id=str(new_member.id),
                action=action,
                new_value=msg
            ))
        db.commit()
    except ValueError as ve:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    db.add(models.MemberLog(
        member_id=new_member.id,
        action="SIGNUP",
        detail=f"User registered ({new_member.email})",
        ip_address=req_obj.headers.get("x-forwarded-for") if req_obj and req_obj.headers.get("x-forwarded-for") else (req_obj.client.host if req_obj and req_obj.client else None),
        user_agent=(req_obj.headers.get("user-agent") or "")[:250] if req_obj else None,
    ))
    db.commit()

    sponsor_name = sponsor.full_name if sponsor else "TeloxLife"
    sponsor_email = sponsor.email if sponsor else "support@teloxlife.com"
    sponsor_username = sponsor.username if sponsor else "TeloxLife"

    upline_name = upline.full_name if upline else "TeloxLife"
    upline_username = upline.username if upline else "TeloxLife"

    subject = "Welcome to TeloxLife!"
    body = f'Welcome to the TeloxLife network, {new_member.full_name or "Partner"}!\n\nYour account has been successfully created.\n\nYour Sponsor: {sponsor_name} ({sponsor_email})'
    
    # Send App Intrinsic Message
    db.add(models.Notification(
        member_id=new_member.id,
        title=subject,
        content=body
    ))
    db.commit()

    # 7. Send Emails
    try:
        from email_utils import send_email
        
        # A. Email to new member
        new_member_subject = "Welcome to TeloXLife!"
        new_member_body = f"""<html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <h2 style="color: #d4af37;">Welcome to TeloXLife!</h2>
            <p>Dear {new_member.full_name or 'Partner'},</p>
            <p>Your TeloXLife account has been successfully created. Here are your registration details:</p>
            <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold; width: 150px;">Username:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.username}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">TeloX ID:</td><td style="padding: 8px; border-bottom: 1px solid #ddd; font-family: monospace;">{new_member.telox_id}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Email:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.email}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Sponsor:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{sponsor_name} ({sponsor_username})</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Upline Parent:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{upline_name} ({upline_username})</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Leg Position:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.position}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Center:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.center or 'N/A'}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Branch:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.branch or 'N/A'}</td></tr>
            </table>
            <p style="margin-top: 20px;">Welcome to our team! We are thrilled to have you with us.</p>
            <p>Best regards,<br>TeloXLife Team</p>
        </body>
        </html>"""
        send_email(new_member.email, new_member_subject, new_member_body)

        # B. Email to sponsor
        if sponsor and sponsor.email:
            sponsor_subject = "New Member Sponsored Successfully!"
            sponsor_body = f"""<html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <h2 style="color: #d4af37;">New Member Sponsored</h2>
                <p>Dear {sponsor.full_name},</p>
                <p>Congratulations! A new member has registered under your sponsorship.</p>
                <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
                    <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold; width: 150px;">Name:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.full_name}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Username:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.username}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">TeloX ID:</td><td style="padding: 8px; border-bottom: 1px solid #ddd; font-family: monospace;">{new_member.telox_id}</td></tr>
                    <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Position:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.position} under Upline {upline_name} ({upline_username})</td></tr>
                </table>
                <p style="margin-top: 20px;">Keep up the great work in building your network!</p>
                <p>Best regards,<br>TeloXLife Team</p>
            </body>
            </html>"""
            send_email(sponsor.email, sponsor_subject, sponsor_body)

        # C. Email to admin
        admin_subject = f"System Alert: New Member Registration - {new_member.username}"
        admin_body = f"""<html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <h2 style="color: #d4af37;">New Member Registered</h2>
            <p>A new member has successfully registered in the system:</p>
            <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold; width: 150px;">Name:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.full_name}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Username:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.username}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">TeloX ID:</td><td style="padding: 8px; border-bottom: 1px solid #ddd; font-family: monospace;">{new_member.telox_id}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Email:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.email}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Sponsor:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{sponsor_name} ({sponsor_username})</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Upline Parent:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{upline_name} ({upline_username})</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Leg Position:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.position}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Center:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.center or 'N/A'}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #ddd; font-weight: bold;">Branch:</td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{new_member.branch or 'N/A'}</td></tr>
            </table>
        </body>
        </html>"""
        send_email("admin@teloxlife.com", admin_subject, admin_body)
        send_email("usazeus1@gmail.com", admin_subject, admin_body)
    except Exception as mail_err:
        print(f"Failed to send email notifications: {mail_err}")

    return new_member

@app.get("/api/auth/logout")
def logout(
    request: Request,
    db: Session = Depends(database.get_db),
    current_user: models.Member = Depends(get_current_member),
):
    db.add(models.MemberLog(
        member_id=current_user.id,
        action="LOGOUT",
        detail=f"User logged out ({current_user.email})",
        ip_address=request.client.host if request.client else None,
        user_agent=(request.headers.get("user-agent") or "")[:250],
    ))
    db.commit()
    return {"message": "Logged out successfully"}

@app.patch("/api/auth/me", response_model=schemas.MemberResponse)
def patch_me(req: schemas.MemberUpdate, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    # Validate string field lengths against DB column limits
    field_limits = {
        'full_name': 200, 'country': 100, 'phone': 50,
        'shipping_address': 500, 'street': 200, 'street2': 200,
        'city': 100, 'state': 100, 'zip_code': 20,
        'trc20_address': 100, 'erc20_address': 100, 'bep20_address': 100,
        'usdt_wallet_address': 100, 'thumbnail_url': 500, 'username': 50
    }
    for field, max_len in field_limits.items():
        val = getattr(req, field, None)
        if val is not None and len(val.strip()) > max_len:
            raise HTTPException(status_code=400, detail=f"{field} is too long (max {max_len} characters)")

    # Validate username update
    if req.username is not None:
        new_username = req.username.strip()
        if new_username != current_user.username:
            if (current_user.username_updates or 0) >= 1:
                raise HTTPException(status_code=400, detail="You can only change your username once.")
            
            import re
            if not re.match(r'^[a-zA-Z0-9_]+$', new_username):
                raise HTTPException(status_code=400, detail="Username must be alphanumeric (letters, numbers, and underscores only).")
            if len(new_username) < 4:
                raise HTTPException(status_code=400, detail="Username must be 4 characters or longer.")
            
            existing = db.query(models.Member).filter(models.Member.username == new_username).first()
            if existing and existing.id != current_user.id:
                raise HTTPException(status_code=400, detail="This username is already taken by another user.")
            
            current_user.username = new_username
            current_user.username_updates = (current_user.username_updates or 0) + 1

    # Block changes if account is frozen
    if current_user.is_frozen:
        if req.usdt_wallet_address is not None or req.trc20_address is not None or req.erc20_address is not None or req.bep20_address is not None:
            raise HTTPException(status_code=403, detail="Your account is frozen. You cannot change wallet addresses.")

    # Validate USDT wallet address — block changes if already issued
    if req.usdt_wallet_address is not None:
        addr = req.usdt_wallet_address.strip()
        # If user already has an approved on-chain wallet, do not allow overwriting
        if current_user.usdt_wallet_status == "APPROVED" and current_user.usdt_wallet_address:
            if addr != current_user.usdt_wallet_address:
                raise HTTPException(status_code=400, detail="Your on-chain wallet address is system-issued and cannot be changed. Use the USDT On-chain Withdraw section to send funds to an external wallet.")
        elif addr and not is_valid_trc20(addr):
            raise HTTPException(status_code=400, detail="Invalid USDT TRC20 wallet address format. Must be a 34-character address starting with 'T'.")
        req.usdt_wallet_address = addr

    # Validate external sending wallet addresses (used to identify USDT
    # deposits): TRC-20 must be a 34-char 'T' base58 address; BEP-20/ERC-20
    # must be a 0x EVM address.
    if req.trc20_address is not None:
        trc = req.trc20_address.strip()
        if trc and not is_valid_trc20(trc):
            raise HTTPException(status_code=400, detail="Invalid TRC-20 sending address format. Must be a 34-character address starting with 'T'.")
        req.trc20_address = trc or None
    if req.bep20_address is not None:
        bep = req.bep20_address.strip()
        if bep and not is_valid_evm_address(bep):
            raise HTTPException(status_code=400, detail="Invalid BEP-20 sending address format. Must be a 0x address (42 characters).")
        req.bep20_address = bep or None
    if req.erc20_address is not None:
        erc = req.erc20_address.strip()
        if erc and not is_valid_evm_address(erc):
            raise HTTPException(status_code=400, detail="Invalid ERC-20 sending address format. Must be a 0x address (42 characters).")
        req.erc20_address = erc or None

    if req.full_name is not None: current_user.full_name = req.full_name
    if req.country is not None: current_user.country = req.country
    if req.phone is not None: current_user.phone = req.phone
    if req.shipping_address is not None: current_user.shipping_address = req.shipping_address
    if req.street is not None: current_user.street = req.street
    if req.street2 is not None: current_user.street2 = req.street2
    if req.city is not None: current_user.city = req.city
    if req.state is not None: current_user.state = req.state
    if req.zip_code is not None: current_user.zip_code = req.zip_code
    if req.trc20_address is not None: current_user.trc20_address = req.trc20_address
    if req.erc20_address is not None: current_user.erc20_address = req.erc20_address
    if req.bep20_address is not None: current_user.bep20_address = req.bep20_address
    if req.usdt_wallet_address is not None: current_user.usdt_wallet_address = req.usdt_wallet_address
    if req.thumbnail_url is not None: current_user.thumbnail_url = req.thumbnail_url
    if req.is_center_role is not None: current_user.is_center_role = req.is_center_role
    if req.is_branch_role is not None: current_user.is_branch_role = req.is_branch_role
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Failed to save profile: {str(e)}")
    db.refresh(current_user)
    data = schemas.MemberResponse.model_validate(current_user)
    data.is_admin = crud.is_admin(current_user)
    return data

@app.post("/api/auth/change-email")
def change_email(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """One-time email change with verification code. After verification, only Admin can change email."""
    new_email = req.get("new_email", "").strip().lower()
    code = req.get("verification_code", "").strip()
    if not new_email or not code:
        raise HTTPException(status_code=400, detail="Email and verification code are required")
    if current_user.email_verified:
        raise HTTPException(status_code=403, detail="Email already verified and locked. Contact Admin to change.")
    # Check new email not already taken
    existing = crud.get_member_by_email(db, email=new_email)
    if existing and existing.id != current_user.id:
        raise HTTPException(status_code=400, detail="This email is already registered to another account")
    # Validate verification code
    verification = db.query(models.EmailVerification).filter(
        models.EmailVerification.email == new_email,
        models.EmailVerification.verification_code == code,
        models.EmailVerification.purpose == 'EMAIL_CHANGE',
        models.EmailVerification.is_used == False
    ).first()
    if not verification or verification.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired verification code")
    # Update email
    old_email = current_user.email
    current_user.email = new_email
    current_user.email_verified = True
    verification.is_used = True
    # Log
    db.add(models.AdminLog(
        admin_id=current_user.id,
        target_type='MEMBER',
        target_id=str(current_user.id),
        action='EMAIL_CHANGE',
        old_value=old_email,
        new_value=new_email
    ))
    db.commit()
    db.refresh(current_user)
    # Generate new token with updated email
    token = auth.create_access_token(data={"sub": current_user.email})
    return {"message": "Email updated successfully", "new_token": token}

@app.post("/api/auth/request-password-reset")
def request_password_reset(req: schemas.EmailVerificationCreate, db: Session = Depends(database.get_db)):
    user = crud.get_member_by_email(db, email=req.email)
    if not user:
        raise HTTPException(status_code=404, detail="Email not found")
    code = auth.generate_verification_code()
    expires = datetime.now(timezone.utc) + timedelta(minutes=15)
    verification = models.EmailVerification(email=req.email, verification_code=code, purpose='RESET', expires_at=expires)
    db.add(verification)
    db.commit()
    auth.send_password_reset_email(req.email, code)
    return {"message": "Reset code sent"}

@app.post("/api/auth/reset-password")
def reset_password(req: schemas.EmailVerificationConfirm, db: Session = Depends(database.get_db)):
    verification = db.query(models.EmailVerification).filter(models.EmailVerification.email == req.email, models.EmailVerification.verification_code == req.verification_code, models.EmailVerification.purpose == 'RESET', models.EmailVerification.is_used == False).first()
    if not verification or verification.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired code")
    user = crud.get_member_by_email(db, email=req.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.hashed_password = auth.get_password_hash(req.password)
    verification.is_used = True
    db.add(models.MemberLog(
        member_id=user.id,
        action="PASSWORD_RESET",
        detail=f"Password reset successful ({user.email})",
    ))
    db.commit()
    return {"message": "Password updated successfully"}

@app.post("/api/network/invite")
def invite_member(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    email = req.get("email")
    position = req.get("position", "LEFT")
    upline_id = req.get("parent_id") or str(current_user.id)
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")

    registration_link = f"https://teloxlife.com/register?sponsor_code={current_user.telox_id}&upline_id={upline_id}&position={position}"
    subject = "Join TeloxLife"
    body = f'<html><body><h2>Join TeloxLife</h2><p>You have been invited by {current_user.full_name or current_user.email}!</p><p>Click the link below to verify your email and complete registration.</p><a href="{registration_link}">Complete Registration</a></body></html>'

    from email_utils import send_email
    success = send_email(email, subject, body)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to send email")

    return {"message": "Invitation sent"}

@app.get("/api/wallet/summary")
def get_wallet_summary(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Enhanced Wallet Summary with Today's, Weekly, and Monthly Acquisition and Probation Check."""
    from datetime import timedelta
    pst_now = get_pst_now()
    
    # Calculate UTC range for "today" in PST (avoids timezone mismatch with func.date)
    today_start_pst = pst_now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_start_utc = today_start_pst.astimezone(timezone.utc)
    today_end_utc = (today_start_pst + timedelta(days=1)).astimezone(timezone.utc)
    
    # Calculate UTC datetimes for week and month start to properly filter created_at
    # Weekly resets every Tuesday (Mon=0, Tue=1, Wed=2...)
    days_since_tuesday = (pst_now.weekday() - 1) % 7
    week_start_pst = (pst_now - timedelta(days=days_since_tuesday)).replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Monthly resets on the 28th of every month
    if pst_now.day >= 28:
        month_start_pst = pst_now.replace(day=28, hour=0, minute=0, second=0, microsecond=0)
    else:
        # Go to the 28th of the previous month
        if pst_now.month == 1:
            month_start_pst = pst_now.replace(year=pst_now.year - 1, month=12, day=28, hour=0, minute=0, second=0, microsecond=0)
        else:
            month_start_pst = pst_now.replace(month=pst_now.month - 1, day=28, hour=0, minute=0, second=0, microsecond=0)
    
    week_start_utc = week_start_pst.astimezone(timezone.utc)
    month_start_utc = month_start_pst.astimezone(timezone.utc)

    # 1. Calculate Earnings
    today_earnings = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_([
            "COMMISSION", "COMMISSION_REVERSAL",
            "DAILY_DIVIDEND", "DAILY_DIVIDEND_REVERSAL",
            "RANK_BONUS", "RANK_BONUS_REVERSAL",
            "CENTER_BONUS", "CENTER_BONUS_REVERSAL",
            "BRANCH_BONUS", "BRANCH_BONUS_REVERSAL",
            "AGENT_FEE_INCOME"
        ]),
        models.Transaction.created_at >= today_start_utc,
        models.Transaction.created_at < today_end_utc
    ).scalar() or 0

    # Per-type breakdowns for today
    today_daily_dividend = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["DAILY_DIVIDEND", "DAILY_DIVIDEND_REVERSAL"]),
        models.Transaction.created_at >= today_start_utc,
        models.Transaction.created_at < today_end_utc
    ).scalar() or 0

    today_rank_bonus = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["RANK_BONUS", "RANK_BONUS_REVERSAL"]),
        models.Transaction.created_at >= today_start_utc,
        models.Transaction.created_at < today_end_utc
    ).scalar() or 0

    today_commission = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["COMMISSION", "COMMISSION_REVERSAL"]),
        models.Transaction.created_at >= today_start_utc,
        models.Transaction.created_at < today_end_utc
    ).scalar() or 0

    # Weekly: Star Ranker Rank Bonus only (1, 2, 3 Star, including reversals)
    weekly_earnings = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["RANK_BONUS", "RANK_BONUS_REVERSAL"]),
        models.Transaction.created_at >= week_start_utc,
        or_(
            models.Transaction.description.like("%1 Star%"),
            models.Transaction.description.like("%2 Star%"),
            models.Transaction.description.like("%3 Star%"),
            models.Transaction.description.like("%1 스타%"),
            models.Transaction.description.like("%2 스타%"),
            models.Transaction.description.like("%3 스타%")
        )
    ).scalar() or 0

    # Monthly for Director+ (Director, Master, Globalist Rank Bonus only, including reversals)
    monthly_director_earnings = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["RANK_BONUS", "RANK_BONUS_REVERSAL"]),
        models.Transaction.created_at >= month_start_utc,
        or_(
            models.Transaction.description.like("%Director%"),
            models.Transaction.description.like("%Master%"),
            models.Transaction.description.like("%Globalist%"),
            models.Transaction.description.like("%이사%"),
            models.Transaction.description.like("%글로벌리스트%")
        )
    ).scalar() or 0

    # Monthly for Management (Center & Branch Bonuses only, including reversals + agent fee income)
    monthly_management_earnings = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["CENTER_BONUS", "CENTER_BONUS_REVERSAL", "BRANCH_BONUS", "BRANCH_BONUS_REVERSAL", "AGENT_FEE_INCOME"]),
        models.Transaction.created_at >= month_start_utc
    ).scalar() or 0

    # 2. Probation Status
    is_probation = logic.is_in_probation(current_user, db)

    # 3. Network stats (reused from original)
    def get_stats(member_id):
        if not member_id: return {"count": 0, "volume": 0}
        children = db.query(models.Member).filter(models.Member.parent_id == member_id).all()
        total_count = len(children)
        total_volume = sum(float(c.accumulated_sales) for c in children)
        for c in children:
            res = get_stats(c.id)
            total_count += res["count"]
            total_volume += res["volume"]
        return {"count": total_count, "volume": total_volume}

    left_child = db.query(models.Member).filter(models.Member.parent_id == current_user.id, models.Member.position == "LEFT").first()
    right_child = db.query(models.Member).filter(models.Member.parent_id == current_user.id, models.Member.position == "RIGHT").first()
    left_stats = get_stats(left_child.id) if left_child else {"count": 0, "volume": 0}
    right_stats = get_stats(right_child.id) if right_child else {"count": 0, "volume": 0}

    # Calculate Pending Payouts
    pending_payout_total = db.query(func.sum(models.PayoutRequest.amount)).filter(
        models.PayoutRequest.member_id == current_user.id,
        models.PayoutRequest.status == "PENDING"
    ).scalar() or 0

    # Calculate Accumulated Purchase from completed orders
    accumulated_purchase = db.query(func.sum(models.Order.total_amount)).filter(
        models.Order.member_id == current_user.id,
        models.Order.status == "COMPLETED"
    ).scalar() or 0

    # Current cycle purchase: the most recent completed order that renewed bonus earning progress
    last_order = db.query(models.Order).filter(
        models.Order.member_id == current_user.id,
        models.Order.status == "COMPLETED"
    ).order_by(models.Order.created_at.desc()).first()
    cycle_purchase = float(last_order.total_amount) if last_order else 0
    cycle_purchase_date = last_order.created_at.strftime('%Y-%m-%d') if last_order else None

    # Total accumulated sponsor commissions (lifetime, including reversals)
    total_commission = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["COMMISSION", "COMMISSION_REVERSAL"])
    ).scalar() or 0

    # Total accumulated rank bonuses (lifetime, including reversals)
    total_rank_bonus = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["RANK_BONUS", "RANK_BONUS_REVERSAL"])
    ).scalar() or 0

    # Total accumulated daily dividends (lifetime, including reversals)
    total_daily_dividend = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["DAILY_DIVIDEND", "DAILY_DIVIDEND_REVERSAL"])
    ).scalar() or 0

    # Total accumulated center bonuses (lifetime, including reversals + center fee income)
    total_center_bonus = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["CENTER_BONUS", "CENTER_BONUS_REVERSAL", "AGENT_FEE_INCOME"])
    ).scalar() or 0

    # Total accumulated branch bonuses (lifetime, including reversals)
    total_branch_bonus = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["BRANCH_BONUS", "BRANCH_BONUS_REVERSAL"])
    ).scalar() or 0

    # Total paid out (finalized payouts)
    total_paid_out = db.query(func.sum(models.PayoutRequest.amount)).filter(
        models.PayoutRequest.member_id == current_user.id,
        models.PayoutRequest.status == "PAID"
    ).scalar() or 0

    # Calculate paying out available after fees (8% if has onchain wallet, 10% for Cash payout)
    net_avail = max(Decimal('0.00'), current_user.cash_wallet - Decimal(str(pending_payout_total)))
    has_onchain_wallet = current_user.usdt_deposit_address is not None and current_user.usdt_wallet_status == "APPROVED"
    factor = Decimal('0.92') if has_onchain_wallet else Decimal('0.90')
    paying_out_avail = net_avail * factor

    return {
        "cash_wallet": float(current_user.cash_wallet),
        "accumulated_sales": float(current_user.accumulated_sales),
        "highest_purchase": float(current_user.highest_purchase or 0),
        "cash_accumulated": float(current_user.accumulated_income),
        "current_cycle_income": float(current_user.current_cycle_income or 0),
        "current_cycle_sales": float(current_user.current_cycle_sales or 0),
        "today_acquisition": float(today_earnings),
        "today_daily_dividend": float(today_daily_dividend),
        "today_rank_bonus": float(today_rank_bonus),
        "today_commission": float(today_commission),
        "weekly_acquisition": float(weekly_earnings),
        "monthly_acquisition": float(monthly_director_earnings),
        "monthly_management": float(monthly_management_earnings),
        "paying_out_available": float(paying_out_avail),
        "is_in_probation": is_probation,
        "team_sales": float(left_stats["volume"] + right_stats["volume"]),
        "left_leg_volume": float(left_stats["volume"]),
        "right_leg_volume": float(right_stats["volume"]),
        "left_leg_count": left_stats["count"],
        "right_leg_count": right_stats["count"],
        "telox_coins": float(current_user.telox_coins),
        "rank": current_user.rank,
        "is_center_role": current_user.is_center_role,
        "is_branch_role": current_user.is_branch_role,
        "center": current_user.center,
        "branch": current_user.branch,
        "pending_payout_total": float(pending_payout_total),
        "accumulated_purchase": float(accumulated_purchase),
        "cycle_purchase": cycle_purchase,
        "cycle_purchase_date": cycle_purchase_date,
        "total_commission": float(total_commission),
        "total_rank_bonus": float(total_rank_bonus),
        "total_daily_dividend": float(total_daily_dividend),
        "total_center_bonus": float(total_center_bonus),
        "total_branch_bonus": float(total_branch_bonus),
        "total_paid_out": float(total_paid_out)
    }

@app.get("/api/wallet/today")
def get_wallet_today(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """List all transactions for today (PST)."""
    from datetime import timedelta
    pst_now = get_pst_now()
    today_start_pst = pst_now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_start_utc = today_start_pst.astimezone(timezone.utc)
    today_end_utc = (today_start_pst + timedelta(days=1)).astimezone(timezone.utc)
    txs = db.query(models.Transaction).filter(
        models.Transaction.member_id == current_user.id,
        models.Transaction.tx_type.in_(["COMMISSION", "DAILY_DIVIDEND", "RANK_BONUS", "CENTER_BONUS", "BRANCH_BONUS"]),
        models.Transaction.created_at >= today_start_utc,
        models.Transaction.created_at < today_end_utc
    ).order_by(models.Transaction.created_at.desc()).all()

    return [{"tx_type": t.tx_type, "amount": float(t.amount), "currency": t.currency or "USD", "description": t.description, "created_at": format_dt(t.created_at)} for t in txs]

@app.get("/api/wallet/sponsored-members")
def get_sponsored_members(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    sponsored = db.query(models.Member).filter(models.Member.sponsor_id == current_user.id).order_by(models.Member.created_at.desc()).all()
    return [{
        "name": m.full_name or "N/A",
        "email": m.email,
        "telox_id": m.telox_id or "N/A",
        "sponsored_date": format_dt(m.created_at)
    } for m in sponsored]


def format_dt(dt):
    from datetime import timezone
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()

def is_valid_trc20(address: str) -> bool:
    if not address or len(address) != 34 or address[0] != 'T':
        return False
    base58_chars = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")
    return all(c in base58_chars for c in address)


def is_valid_evm_address(address: str) -> bool:
    a = (address or "").strip()
    return bool(a) and a.startswith("0x") and len(a) == 42 and all(c in "0123456789abcdefABCDEF" for c in a[2:])


def member_payout_destination(member):
    """Resolve on-chain payout destination as (address, network).
    Prefers APPROVED wallets; TRC-20 and BEP-20 treated equally."""
    trc = (member.usdt_wallet_address or "").strip() or (member.usdt_deposit_address or "").strip()
    trc_ok = trc and is_valid_trc20(trc) and (member.usdt_wallet_status == "APPROVED" or member.usdt_deposit_address == trc)
    if trc_ok:
        return trc, "TRC-20"
    bep = (member.usdt_bep20_wallet_address or "").strip() or (member.usdt_bep20_deposit_address or "").strip()
    if bep and is_valid_evm_address(bep) and member.usdt_bep20_wallet_status == "APPROVED":
        return bep, "BEP-20"
    return "", ""

@app.post("/api/wallet/request-payout")
def request_payout(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    usdt_maintenance_guard()
    amount = Decimal(str(req.get("amount", 0)))
    MIN_PAYOUT_AMOUNT = Decimal("100.00")
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Payout request amount must be greater than 0")
    if amount < MIN_PAYOUT_AMOUNT:
        raise HTTPException(status_code=400, detail=f"Minimum payout request amount is ${float(MIN_PAYOUT_AMOUNT)} USD")

    # Approved on-chain wallet on either network (TRC-20 or BEP-20) -> USDT payout.
    trc_ok = current_user.usdt_deposit_address is not None and current_user.usdt_wallet_status == "APPROVED"
    bep_ok = current_user.usdt_bep20_deposit_address is not None and current_user.usdt_bep20_wallet_status == "APPROVED"
    # Also consider registered external wallets (e.g., wcl392700 has BEP20 external but no custodial deposit)
    has_reg_trc = bool((current_user.usdt_wallet_address or "").strip())
    has_reg_bep = bool((current_user.usdt_bep20_wallet_address or "").strip()) and current_user.usdt_bep20_wallet_status == "APPROVED"
    has_onchain_wallet = trc_ok or bep_ok or has_reg_trc or has_reg_bep

    payout_network = None
    wallet_addr = ""
    if has_onchain_wallet:
        wallet_addr, payout_network = member_payout_destination(current_user)
        if not wallet_addr:
            raise HTTPException(status_code=400, detail="You have not provided your USDT receiving wallet address")

    if current_user.is_frozen:
        raise HTTPException(status_code=403, detail="Your account is frozen. Withdrawals and payouts are disabled.")

    if logic.is_in_probation(current_user, db):
        raise HTTPException(status_code=403, detail="Account is in 14-day probation period after first purchase. Payouts are disabled.")

    # Enforce maximum payout limit: net available cash (minus pending requests) minus fees
    pending_payout_total = db.query(func.sum(models.PayoutRequest.amount)).filter(
        models.PayoutRequest.member_id == current_user.id,
        models.PayoutRequest.status == "PENDING"
    ).scalar() or 0
    
    net_available = max(Decimal('0.00'), current_user.cash_wallet - Decimal(str(pending_payout_total)))
    
    # 8% fee for automatic on-chain USDT payout, 10% for manual cash payout
    factor = Decimal('0.92') if has_onchain_wallet else Decimal('0.90')
    max_allowed = net_available * factor
    
    if amount > max_allowed:
        fee_pct_str = "8%" if has_onchain_wallet else "10%"
        raise HTTPException(status_code=400, detail=f"Request amount exceeds available balance after {fee_pct_str} fees (maximum: ${max_allowed:.2f})")

    if has_onchain_wallet:
        # Calculate gross amount and fees
        gross_amount = (amount / Decimal('0.92')).quantize(Decimal('0.01'))
        
        # ── Step 1: Send USDT on-chain from Corporate Wallet to member's registered wallet address ──
        import requests as http_requests
        from usdt_wallet import WALLET_API_URL, CORPORATE_WALLET_INDEX

        try:
            _withdraw_path = "/wallet/bep20/withdraw" if payout_network == "BEP-20" else "/wallet/withdraw"
            resp = http_requests.post(
                f"{WALLET_API_URL}{_withdraw_path}",
                json={
                    "from_index": CORPORATE_WALLET_INDEX,
                    "to_address": wallet_addr,
                    "amount": float(amount)
                },
                timeout=30
            )
            if resp.status_code != 200:
                raise ValueError(f"Gateway returned {resp.status_code}: {resp.text}")
            result = resp.json()
            tx_hash = result.get("tx_hash", "manual")
        except Exception as e:
            raise HTTPException(
                status_code=502,
                detail=f"On-chain USDT transfer failed: {str(e)}. Payout NOT processed. Please try again later."
            )

        # ── Step 2: Bookkeeping ──
        current_user.cash_wallet = max(Decimal('0.00'), current_user.cash_wallet - gross_amount)
        logic.check_rank_retention_downgrade(current_user, db)

        payout_req = models.PayoutRequest(
            member_id=current_user.id,
            amount=amount,
            status="PAID",
            processed_at=datetime.now(timezone.utc),
            notes=f"Auto USDT Payout | On-chain TX: {tx_hash}"
        )
        db.add(payout_req)

        # Log PAYOUT transaction (cash_wallet deduction)
        description_text = f"Auto USDT Payout: Net ${amount:.2f} paid on-chain to registered wallet {wallet_addr}. 8% fees deducted: ${(gross_amount - amount):.2f} (5% TeloX Fee, 3% Center Head Fee). TX: {tx_hash}."
        tx = models.Transaction(
            member_id=current_user.id,
            tx_type='PAYOUT',
            amount=-gross_amount,
            description=description_text
        )
        db.add(tx)

        # Log USDT on-chain transaction record
        usdt_tx = models.UsdtTransaction(
            member_id=current_user.id,
            tx_type="payout",
            amount=amount,
            fee=gross_amount - amount,
            status="completed",
            tx_hash=tx_hash,
            to_address=current_user.usdt_wallet_address,
            from_address="TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu",
            description=f"Auto Payout: ${amount:.2f} USDT sent on-chain to registered wallet {current_user.usdt_wallet_address}"
        )
        db.add(usdt_tx)

        # If the payout destination is the member's own TeloX deposit wallet, the USDT
        # stays inside the platform wallet system — credit their USDT balance.
        if wallet_addr == (current_user.usdt_deposit_address or '').strip():
            current_user.crypto_wallet = (Decimal(str(current_user.crypto_wallet or 0)) + amount).quantize(Decimal("0.000001"))

        # Credit Center Operational Cost (3% of gross) to Center Head
        if current_user.center:
            center_head = db.query(models.Member).filter(
                func.lower(models.Member.center) == func.lower(current_user.center),
                models.Member.is_center_role == True
            ).first()
            if center_head:
                center_fee = (gross_amount * Decimal('0.03')).quantize(Decimal('0.01'))
                center_head.cash_wallet += center_fee
                center_head.accumulated_income += center_fee
                db.add(models.Transaction(
                    member_id=center_head.id,
                    tx_type='AGENT_FEE_INCOME',
                    amount=center_fee,
                    description=f'Center Operational Cost Income (3%): ${center_fee:.2f} from {current_user.email} payout request ${amount:.2f}'
                ))

        # Log Admin Action
        admin_log = models.AdminLog(
            admin_id=current_user.id,
            target_type='PAYOUT_REQUEST',
            target_id=str(payout_req.id),
            action='AUTO_APPROVE_PAYOUT',
            new_value=f"PAID: ${amount:.2f} on-chain to {current_user.usdt_wallet_address} TX: {tx_hash}"
        )
        db.add(admin_log)
        db.commit()

        return {
            "message": "Payout automatically processed on-chain! Net amount sent to your wallet.",
            "auto_paid": True,
            "tx_hash": tx_hash
        }
    else:
        payout_req = models.PayoutRequest(
            member_id=current_user.id,
            amount=amount,
            status="PENDING"
        )
        db.add(payout_req)
        db.commit()
        return {"message": "Payout request submitted successfully. It will be reviewed and processed manually."}

@app.get("/api/wallet/exchange-fee")
def get_exchange_fee(current_user: models.Member = Depends(get_current_member)):
    """Current cash->USDT exchange fee. Rate is operational and may change;
    the UI must not hardcode or advertise it."""
    from usdt_wallet import WALLET_ISSUANCE_GAS_USD  # noqa: ensure module import path warm
    return {"fee_pct": 0.02}

@app.post("/api/wallet/exchange-cash-to-usdt")
def exchange_cash_to_usdt(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Internal exchange: convert Cash Wallet balance into USDT (crypto_wallet) ledger balance at a 2% fee."""
    amount = Decimal(str(req.get("amount", 0)))
    MIN_EXCHANGE_AMOUNT = Decimal("100.00")
    EXCHANGE_FEE_PCT = Decimal("0.02")
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Exchange amount must be greater than 0")
    if amount < MIN_EXCHANGE_AMOUNT:
        raise HTTPException(status_code=400, detail=f"Minimum exchange amount is ${float(MIN_EXCHANGE_AMOUNT):.2f}")
    cash_balance = Decimal(str(current_user.cash_wallet or 0))
    if cash_balance < amount:
        raise HTTPException(status_code=400, detail=f"Insufficient Cash Wallet balance. Available: ${float(cash_balance):.2f}")

    fee = (amount * EXCHANGE_FEE_PCT).quantize(Decimal("0.01"))
    net_usdt = (amount - fee).quantize(Decimal("0.01"))

    current_user.cash_wallet = (cash_balance - amount).quantize(Decimal("0.01"))
    current_user.crypto_wallet = (Decimal(str(current_user.crypto_wallet or 0)) + net_usdt).quantize(Decimal("0.000001"))

    db.add(models.Transaction(
        member_id=current_user.id,
        tx_type="CASH_USDT_EXCHANGE",
        amount=-float(amount),
        currency="USD",
        description=f"Cash->USDT exchange: ${float(amount):.2f} at 2% fee (${float(fee):.2f}) credited {float(net_usdt):.2f} USDT"
    ))
    db.commit()

    return {
        "message": f"Exchanged ${float(amount):.2f} -> {float(net_usdt):.2f} USDT (fee ${float(fee):.2f}).",
        "usdt_credited": float(net_usdt),
        "fee_charged": float(fee),
        "cash_wallet": float(current_user.cash_wallet),
        "crypto_wallet": float(current_user.crypto_wallet),
    }


@app.get("/api/wallet/payout-requests")
def get_my_payout_requests(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    reqs = db.query(models.PayoutRequest).filter(models.PayoutRequest.member_id == current_user.id).order_by(models.PayoutRequest.requested_at.desc()).all()
    return reqs

@app.get("/api/admin/requested-payouts")
def admin_get_payout_requests(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    requests = db.query(models.PayoutRequest).order_by(models.PayoutRequest.requested_at.desc()).all()
    return [{
        "id": str(r.id),
        "user_email": r.member.email,
        "telox_id": r.member.telox_id,
        "amount": float(r.amount),
        "status": r.status,
        "requested_at": format_dt(r.requested_at),
        "notes": r.notes,
        "usdt_wallet_address": r.member.usdt_wallet_address
    } for r in requests]

@app.post("/api/admin/payouts/{payout_id}/process")
def admin_process_payout(payout_id: UUID, req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    payout = db.query(models.PayoutRequest).filter(models.PayoutRequest.id == payout_id).first()
    if not payout:
        raise HTTPException(status_code=404, detail="Payout request not found")
    if payout.status != 'PENDING':
        raise HTTPException(status_code=409, detail=f"Payout request already processed (current status: {payout.status})")

    status = req.get("status") # "PAID" or "REJECTED"
    notes = req.get("notes")
    member = payout.member
    has_onchain_wallet = (
        (member.usdt_deposit_address is not None and member.usdt_wallet_status == "APPROVED")
        or (member.usdt_bep20_deposit_address is not None and member.usdt_bep20_wallet_status == "APPROVED")
        or bool((member.usdt_wallet_address or "").strip())
        or (bool((member.usdt_bep20_wallet_address or "").strip()) and member.usdt_bep20_wallet_status == "APPROVED")
    )
    payout_network = None
    if status == "PAID":
        # Calculate gross amount and fees based on wallet status (8% fee for on-chain, 10% for cash)
        factor = Decimal('0.92') if has_onchain_wallet else Decimal('0.90')
        gross_amount = (payout.amount / factor).quantize(Decimal('0.01'))
        fee_pct_str = "8%" if has_onchain_wallet else "10%"
        admin_fee_pct = Decimal('0.05') if has_onchain_wallet else Decimal('0.07')
        center_fee_pct = Decimal('0.03')

        if member.cash_wallet < gross_amount:
            gross_amount = member.cash_wallet

        net_payout = payout.amount  # This is what the member receives

        tx_hash = "manual"
        
        if has_onchain_wallet:
            # Validate member has an on-chain registered wallet address for receiving USDT
            dest_addr, payout_network = member_payout_destination(member)
            if not dest_addr:
                raise HTTPException(status_code=400, detail=f"Member {member.email} does not have a registered USDT receiving address in their profile. They must set it before payout can be approved.")

            # ── Step 1: Send USDT on-chain from Corporate Wallet to member's registered wallet address ──
            import requests as http_requests
            from usdt_wallet import WALLET_API_URL, CORPORATE_WALLET_INDEX

            try:
                _withdraw_path = "/wallet/bep20/withdraw" if payout_network == "BEP-20" else "/wallet/withdraw"
                resp = http_requests.post(
                    f"{WALLET_API_URL}{_withdraw_path}",
                    json={
                        "from_index": CORPORATE_WALLET_INDEX,
                        "to_address": dest_addr,
                        "amount": float(net_payout)
                    },
                    timeout=30
                )
                if resp.status_code != 200:
                    raise ValueError(f"Gateway returned {resp.status_code}: {resp.text}")
                result = resp.json()
                tx_hash = result.get("tx_hash", "manual")
            except Exception as e:
                raise HTTPException(
                    status_code=502,
                    detail=f"On-chain USDT transfer failed: {str(e)}. Payout NOT approved. Please try again or check the gateway."
                )

        # ── Step 2: Do the bookkeeping ──
        member.cash_wallet = max(Decimal('0.00'), member.cash_wallet - gross_amount)
        logic.check_rank_retention_downgrade(member, db)

        payout.status = "PAID"
        payout.processed_at = datetime.now(timezone.utc)
        payout.admin_id = current_user.id
        
        if has_onchain_wallet:
            payout.notes = f"{notes or ''} | On-chain TX: {tx_hash}"
            description_text = f"Payout Processed: Net ${net_payout:.2f} paid on-chain to registered wallet {member.usdt_wallet_address}. 8% fees deducted: ${(gross_amount - net_payout):.2f} (5% Admin Fee, 3% Center Operational Cost). TX: {tx_hash}. {notes or ''}"
        else:
            payout.notes = f"{notes or ''} | Manual Cash Payout"
            description_text = f"Manual Cash Payout Processed: Net ${net_payout:.2f} paid manually. 10% fees deducted: ${(gross_amount - net_payout):.2f} (7% Admin Fee, 3% Center Operational Cost). {notes or ''}"

        # Log PAYOUT transaction (cash_wallet deduction)
        tx = models.Transaction(
            member_id=member.id,
            tx_type='PAYOUT',
            amount=-gross_amount,
            description=description_text
        )
        db.add(tx)

        if has_onchain_wallet:
            # Log USDT on-chain transaction record
            usdt_tx = models.UsdtTransaction(
                member_id=member.id,
                tx_type="payout",
                amount=net_payout,
                fee=gross_amount - net_payout,
                status="completed",
                tx_hash=tx_hash,
                to_address=member.usdt_wallet_address,
                from_address="TRVZ9Bnz1coNEvemPcQ5GBpcq69ggvFjzu",
                description=f"Payout: ${net_payout:.2f} USDT sent on-chain to registered wallet {member.usdt_wallet_address} (Payout #{str(payout_id)[:8]})"
            )
        db.add(usdt_tx)

        # If the payout destination is the member's own TeloX deposit wallet, the USDT
        # stays inside the platform wallet system — credit their USDT balance.
        if (member.usdt_wallet_address or '').strip() == (member.usdt_deposit_address or '').strip():
            member.crypto_wallet = (Decimal(str(member.crypto_wallet or 0)) + net_payout).quantize(Decimal("0.000001"))

        # Credit Center Operational Cost (3% of gross) to Center Head
        if member.center:
            center_head = db.query(models.Member).filter(
                func.lower(models.Member.center) == func.lower(member.center),
                models.Member.is_center_role == True
            ).first()
            if center_head:
                center_fee = (gross_amount * Decimal('0.03')).quantize(Decimal('0.01'))
                center_head.cash_wallet += center_fee
                center_head.accumulated_income += center_fee
                db.add(models.Transaction(
                    member_id=center_head.id,
                    tx_type='AGENT_FEE_INCOME',
                    amount=center_fee,
                    description=f'Center Operational Cost Income (3%): ${center_fee:.2f} from {member.email} payout request ${payout.amount:.2f}'
                ))

        # Log Admin Action
        admin_log = models.AdminLog(
            admin_id=current_user.id,
            target_type='PAYOUT_REQUEST',
            target_id=str(payout.id),
            action='APPROVE_PAYOUT',
            new_value=f"PAID: ${net_payout:.2f} on-chain to {member.usdt_wallet_address} TX: {tx_hash}" if has_onchain_wallet else f"PAID: ${net_payout:.2f} manually (Cash)"
        )
        db.add(admin_log)
    elif status == "REJECTED":
        payout.status = "REJECTED"
        payout.processed_at = datetime.now(timezone.utc)
        payout.admin_id = current_user.id
        payout.notes = notes
        
        # Log Admin Action
        admin_log = models.AdminLog(
            admin_id=current_user.id,
            target_type='PAYOUT_REQUEST',
            target_id=str(payout.id),
            action='REJECT_PAYOUT',
            new_value=f"REJECTED: {notes or ''}"
        )
        db.add(admin_log)
    else:
        raise HTTPException(status_code=400, detail="Invalid status. Use 'PAID' or 'REJECTED'")

    db.commit()

    # Send Notification to Member
    msg_title = "Payout Approved" if status == "PAID" else "Payout Rejected"
    if status == "PAID":
        if has_onchain_wallet:
            msg_content = f"Your payout request for ${payout.amount:.2f} has been approved and sent to your on-chain wallet."
        else:
            msg_content = f"Your payout request for ${payout.amount:.2f} has been approved and processed manually as cash."
    else:
        msg_content = f"Your payout request for ${payout.amount} has been rejected."
    if notes:
        msg_content += f"\nAdmin Notes: {notes}"
    
    notification = models.Notification(
        member_id=payout.member_id,
        title=msg_title,
        content=msg_content
    )
    db.add(notification)
    db.commit()

    if status == "PAID":
        if has_onchain_wallet:
            return {"message": f"Payout approved and ${float(net_payout):.2f} USDT sent on-chain", "tx_hash": tx_hash}
        else:
            return {"message": f"Payout approved and ${float(net_payout):.2f} paid manually as cash", "tx_hash": tx_hash}
    return {"message": f"Payout request rejected"}

@app.post("/api/admin/manual-payout")
def admin_manual_payout(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    from decimal import ROUND_HALF_UP
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    member_id_str = req.get("member_id")
    if not member_id_str:
        raise HTTPException(status_code=400, detail="member_id is required")

    try:
        member_id = UUID(member_id_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid member_id format")

    member = db.query(models.Member).filter(models.Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Duplicate-submission guard: reject an identical manual payout for the
    # same member processed within the last 90 seconds (double-click / retry).
    _dup_window = datetime.now(timezone.utc) - timedelta(seconds=90)
    _recent_dup = db.query(models.PayoutRequest).filter(
        models.PayoutRequest.member_id == member.id,
        models.PayoutRequest.status == "PAID",
        models.PayoutRequest.requested_at >= _dup_window,
    ).first()
    if _recent_dup:
        raise HTTPException(
            status_code=409,
            detail=f"A payout for this member was just processed at {_recent_dup.requested_at.strftime('%H:%M:%S')} UTC. "
                   f"Wait 90 seconds before submitting another to avoid duplicates.",
        )

    payout_type = req.get("payout_type", "fixed") # "all" or "fixed"
    wallet_dec = Decimal(str(member.cash_wallet)).quantize(Decimal('0.01'))

    if payout_type == "all":
        gross = wallet_dec
        branch_fee_pct = Decimal(str(req.get("branch_fee_pct", 5.0)))
        center_fee_pct = Decimal(str(req.get("center_fee_pct", 3.0)))
        
        branch_fee = (gross * (branch_fee_pct / Decimal('100.0'))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        center_fee = (gross * (center_fee_pct / Decimal('100.0'))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        net_payout = (gross - branch_fee - center_fee).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    else:
        net_payout = Decimal(str(req.get("net_amount", 0.0))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        branch_fee = Decimal(str(req.get("branch_fee_amount", 0.0))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        center_fee = Decimal(str(req.get("center_fee_amount", 0.0))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        gross = (net_payout + branch_fee + center_fee).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    notes = req.get("notes", "")

    # Perform modifications (only to wallet, not qualification metrics)
    member.cash_wallet -= gross
    logic.check_rank_retention_downgrade(member, db)
    
    now = datetime.now(timezone.utc)
    payout_id = uuid.uuid4()
    
    payout_req = models.PayoutRequest(
        id=payout_id,
        member_id=member.id,
        amount=net_payout,
        status="PAID",
        requested_at=now,
        processed_at=now,
        admin_id=current_user.id,
        notes=f"Manual payout. Deducted: Branch fee (${branch_fee:.2f}) + Center fee (${center_fee:.2f}). Notes: {notes}"
    )
    db.add(payout_req)

    tx = models.Transaction(
        member_id=member.id,
        tx_type='PAYOUT',
        amount=-gross,
        description=f'Payout Processed: Net ${net_payout:.2f} paid. Deducted: Branch fee (${branch_fee:.2f}) + Center fee (${center_fee:.2f}). {notes}'
    )
    db.add(tx)

    # Center Fee Crediting
    if center_fee > 0 and member.center:
        center_head = db.query(models.Member).filter(
            func.lower(models.Member.center) == func.lower(member.center),
            models.Member.is_center_role == True
        ).first()
        if center_head:
            center_head.cash_wallet += center_fee
            center_head.accumulated_income += center_fee
            db.add(models.Transaction(
                member_id=center_head.id,
                tx_type='AGENT_FEE_INCOME',
                amount=center_fee,
                description=f'Center Operational Cost Income: ${center_fee:.2f} from {member.email} payout'
            ))

    # Branch Fee Crediting
    if branch_fee > 0:
        branch_head = db.query(models.Member).filter(models.Member.email == 'usazeus1@gmail.com').first()
        if branch_head:
            branch_head.cash_wallet += branch_fee
            branch_head.accumulated_income += branch_fee
            db.add(models.Transaction(
                member_id=branch_head.id,
                tx_type='BRANCH_BONUS',
                amount=branch_fee,
                description=f'Branch Admin Fee Income: ${branch_fee:.2f} from {member.email} payout'
            ))

    # Admin log
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type='PAYOUT_REQUEST',
        target_id=str(payout_id),
        action='APPROVE_PAYOUT',
        new_value=f"MANUAL_PAID: Gross {gross}, Net {net_payout}"
    )
    db.add(admin_log)

    # Send Notification to Member
    msg_title = "Manual Payout Processed"
    msg_content = f"A manual payout for ${net_payout:.2f} has been processed."
    if notes:
        msg_content += f"\nNotes: {notes}"
    
    notification = models.Notification(
        member_id=member.id,
        title=msg_title,
        content=msg_content
    )
    db.add(notification)
    
    db.commit()

    return {
        "status": "success",
        "member_name": member.full_name,
        "gross_amount": float(gross),
        "net_payout": float(net_payout),
        "branch_fee": float(branch_fee),
        "center_fee": float(center_fee),
        "new_wallet": float(member.cash_wallet)
    }

@app.get("/api/notifications")
def get_notifications(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    notifs = db.query(models.Notification).filter(models.Notification.member_id == current_user.id).order_by(models.Notification.created_at.desc()).all()
    return [{
        "id": str(n.id),
        "title": n.title,
        "content": n.content,
        "is_read": n.is_read,
        "created_at": format_dt(n.created_at)
    } for n in notifs]

@app.get("/api/notifications/unread-count")
def get_unread_count(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    count = db.query(models.Notification).filter(models.Notification.member_id == current_user.id, models.Notification.is_read == False).count()
    return {"count": count}

@app.post("/api/notifications/{notif_id}/read")
def mark_notification_read(notif_id: UUID, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    notif = db.query(models.Notification).filter(models.Notification.id == notif_id, models.Notification.member_id == current_user.id).first()
    if notif:
        notif.is_read = True
        db.commit()
    return {"status": "success"}

@app.post("/api/admin/incentives")
def admin_get_incentives(req: dict = Body(None), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    tx_type = req.get("tx_type") if req else None
    query = db.query(models.Transaction)
    if tx_type == "ALL":
        query = query.filter(models.Transaction.tx_type.in_(["COMMISSION", "DAILY_DIVIDEND", "RANK_BONUS", "CENTER_BONUS", "BRANCH_BONUS"]))
    elif tx_type:
        query = query.filter(models.Transaction.tx_type == tx_type)
    txns = query.order_by(models.Transaction.created_at.desc()).limit(200).all()
    return [{"id": str(t.id), "user_email": db.query(models.Member.email).filter(models.Member.id == t.member_id).scalar(), "tx_type": t.tx_type, "amount": float(t.amount), "currency": t.currency or "USD", "description": t.description, "created_at": format_dt(t.created_at)} for t in txns]

@app.get("/api/admin/users")
def admin_get_users(page: int = 1, per_page: int = 50, q: str = "", db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    query = db.query(models.Member)
    if q:
        like = f"%{q}%"
        from sqlalchemy import or_
        query = query.filter(or_(
            models.Member.email.ilike(like),
            models.Member.full_name.ilike(like),
            models.Member.telox_id.ilike(like),
            models.Member.username.ilike(like)
        ))
    total = query.count()
    total_pages = (total + per_page - 1) // per_page if per_page > 0 else 0
    users = query.order_by(models.Member.created_at.desc()).offset((page - 1) * per_page).limit(per_page).all()

    member_ids = [u.id for u in users]
    member_map = {}
    extra_ids = set()
    for u in users:
        if u.sponsor_id: extra_ids.add(u.sponsor_id)
        if u.parent_id: extra_ids.add(u.parent_id)
    if extra_ids:
        extras = db.query(models.Member).filter(models.Member.id.in_(list(extra_ids))).all()
        for e in extras:
            if e.telox_id:
                member_map[e.id] = f"{e.telox_id} ({e.email})"
            else:
                member_map[e.id] = e.email

    # Aggregate center bonuses for THIS PAGE ONLY
    center_totals = db.query(
        models.Transaction.member_id,
        func.sum(models.Transaction.amount)
    ).filter(
        models.Transaction.tx_type.in_(["CENTER_BONUS", "CENTER_BONUS_REVERSAL", "AGENT_FEE_INCOME"]),
        models.Transaction.member_id.in_(member_ids)
    ).group_by(models.Transaction.member_id).all()
    center_map = {m_id: float(val) for m_id, val in center_totals if m_id is not None}

    # Aggregate branch bonuses for THIS PAGE ONLY
    branch_totals = db.query(
        models.Transaction.member_id,
        func.sum(models.Transaction.amount)
    ).filter(
        models.Transaction.tx_type.in_(["BRANCH_BONUS", "BRANCH_BONUS_REVERSAL"]),
        models.Transaction.member_id.in_(member_ids)
    ).group_by(models.Transaction.member_id).all()
    branch_map = {m_id: float(val) for m_id, val in branch_totals if m_id is not None}
            
    result = []
    issuance_map = {
        ir.member_id: ir for ir in db.query(models.WalletIssuanceRequest).filter(
            models.WalletIssuanceRequest.status.in_(["PENDING_DEPOSIT", "DEPOSIT_RECEIVED"])
        ).all()
    }
    for u in users:
        ir = issuance_map.get(u.id)
        result.append({
            "id": str(u.id),
            "email": u.email,
            "telox_id": u.telox_id,
            "username": u.username,
            "full_name": u.full_name,
            "rank": u.rank,
            "status": u.status,
            "is_admin": u.is_admin,
            "is_center_role": u.is_center_role,
            "is_branch_role": u.is_branch_role,
            "center": u.center,
            "branch": u.branch,
            "cash_wallet": float(u.cash_wallet or 0),
            "accumulated_income": float(u.accumulated_income or 0),
            "created_at": format_dt(u.created_at) if u.created_at else None,
            "sponsor_id": str(u.sponsor_id) if u.sponsor_id else None,
            "sponsor_info": member_map.get(u.sponsor_id, "") if u.sponsor_id else "",
            "parent_id": str(u.parent_id) if u.parent_id else None,
            "upline_info": member_map.get(u.parent_id, "") if u.parent_id else "",
            "position": u.position or "",
            "total_center_bonus": center_map.get(u.id, 0.0),
            "total_branch_bonus": branch_map.get(u.id, 0.0),
            "usdt_wallet_address": u.usdt_wallet_address,
            "usdt_wallet_status": u.usdt_wallet_status or "none",
            "usdt_wallet_network": u.usdt_wallet_network or "TRC-20",
            "usdt_bep20_wallet_address": u.usdt_bep20_wallet_address,
            "usdt_bep20_wallet_status": u.usdt_bep20_wallet_status or "none",
            "is_frozen": u.is_frozen or False,
            "issuance_status": ir.status if ir else None,
            "issuance_network": (ir.network if ir else None) or "TRC-20",
            "issuance_external_from": ir.external_from_address if ir else None,
            "issuance_expected_amount": float(ir.expected_amount or WALLET_ISSUANCE_TOTAL) if ir else None,
            "issuance_deposit_tx": (ir.deposit_tx_hash or "")[:16] if ir and ir.deposit_tx_hash else None
        })
    return {
        "data": result,
        "total": total,
        "total_pages": total_pages,
        "page": page,
        "per_page": per_page
    }

@app.get("/api/admin/high-rankers")
def admin_get_high_rankers(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    high_ranks = ['1 Star', '2 Star', '3 Star', 'Director', 'Master', 'Globalist']
    users = db.query(models.Member).filter(models.Member.rank.in_(high_ranks)).all()
    
    member_map = {}
    all_users = db.query(models.Member.id, models.Member.email, models.Member.telox_id).all()
    for m_id, m_email, m_telox_id in all_users:
        if m_telox_id:
            member_map[m_id] = f"{m_telox_id} ({m_email})"

    # Build the full tree once in memory and compute every member's total downline
    # sales bottom-up (single pass, no per-node DB queries).
    all_ids = [m_id for m_id, _, _ in all_users]
    sales_by_id = {}
    children_map = {}
    rows = db.query(models.Member.id, models.Member.parent_id, models.Member.accumulated_sales).all()
    for m_id, m_parent_id, m_sales in rows:
        sales_by_id[m_id] = float(m_sales or 0)
        if m_parent_id is not None:
            children_map.setdefault(m_parent_id, []).append(m_id)
    downline_sales = {mid: 0.0 for mid in all_ids}
    # Iterative post-order traversal so deep trees cannot hit Python recursion limits.
    for root_id in all_ids:
        stack = [(root_id, False)]
        while stack:
            node, visited = stack.pop()
            kids = children_map.get(node, [])
            if visited:
                downline_sales[root_id] += sales_by_id.get(node, 0.0)
                for k in kids:
                    downline_sales[root_id] += downline_sales[k]
            else:
                stack.append((node, True))
                for k in kids:
                    stack.append((k, False))

    result = []
    for u in users:
        def get_current_rank_date(member, rank_name):
            promo_tx = db.query(models.Transaction.created_at).filter(
                models.Transaction.member_id == member.id,
                models.Transaction.tx_type == 'RANK_PROMOTION',
                models.Transaction.description.ilike(f'Promoted to {rank_name}!%')
            ).order_by(models.Transaction.created_at.asc()).first()
            if promo_tx:
                return promo_tx[0]
            rank_tx = db.query(models.Transaction.created_at).filter(
                models.Transaction.member_id == member.id,
                models.Transaction.tx_type == 'RANK_BONUS',
                models.Transaction.description.ilike(f'{rank_name}%')
            ).order_by(models.Transaction.created_at.asc()).first()
            if rank_tx:
                return rank_tx[0]
            first_order = db.query(models.Order.created_at).filter(
                models.Order.member_id == member.id,
                models.Order.status == 'COMPLETED'
            ).order_by(models.Order.created_at.asc()).first()
            if first_order:
                return first_order[0]
            return member.created_at

        result.append({
            "id": str(u.id),
            "email": u.email,
            "telox_id": u.telox_id,
            "full_name": u.full_name,
            "rank": u.rank,
            "status": u.status,
            "is_admin": u.is_admin,
            "center": u.center,
            "branch": u.branch,
            "cash_wallet": float(u.cash_wallet or 0),
            "accumulated_income": float(u.accumulated_income or 0),
            "accumulated_sales": float(u.accumulated_sales or 0),
            "downline_sales": downline_sales.get(u.id, 0.0),
            "sponsor_id": str(u.sponsor_id) if u.sponsor_id else None,
            "sponsor_info": member_map.get(u.sponsor_id, "") if u.sponsor_id else "",
            "qualified_at": get_current_rank_date(u, u.rank).isoformat() if u.rank else None,
            "is_frozen": u.is_frozen or False
        })
        
    return result

@app.get("/api/admin/orders")
def admin_get_orders(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    orders = db.query(models.Order).order_by(models.Order.created_at.desc()).all()
    result = []
    for o in orders:
        member = db.query(models.Member).filter(models.Member.id == o.member_id).first()
        result.append({
            "id": str(o.id),
            "member_id": str(o.member_id),
            "user_email": member.email if member else "Unknown",
            "full_name": member.full_name if member else "Unknown",
            "total_amount": float(o.total_amount),
            "points_earned": float(o.points_earned or 0),
            "status": o.status,
            "created_at": format_dt(o.created_at)
        })
    return result

@app.get("/api/admin/stats")
def admin_get_stats_legacy(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    return {
        "total_users": db.query(models.Member).count(),
        "total_sales": float(db.query(func.sum(models.Order.total_amount)).filter(models.Order.status == 'COMPLETED').scalar() or 0),
        "total_points": int(db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.tx_type == 'POINTS_EARNED').scalar() or 0),
        "total_incentives": float(db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.tx_type.in_(['COMMISSION', 'DAILY_DIVIDEND', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS'])).scalar() or 0)
    }

@app.get("/api/orders", response_model=List[schemas.OrderResponse])
def get_orders(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    orders = db.query(models.Order).filter(models.Order.member_id == current_user.id).order_by(models.Order.created_at.desc()).all()
    return orders

def send_checkout_admin_email(order: models.Order, member: models.Member, db: Session):
    from email_utils import send_email
    subject = f"[TeloxLife] New Order Placed: #{str(order.id)[:8]} ({order.status})"
    
    # Get item names and quantities
    item_details = []
    for item in order.items:
        product_name = item.product.name_en if item.product else f"Product #{item.product_id}"
        item_details.append(f"<li>{product_name} x {item.quantity} (${float(item.unit_price):.2f} each)</li>")
    
    items_html = "<ul>" + "".join(item_details) + "</ul>"
    
    # Calculate totals
    subtotal = float(order.total_amount)
    total_fee = float((order.fee_cash_wallet or 0) + (order.fee_usdt_wallet or 0) + (order.fee_new_money or 0))
    cash_total = float(order.pay_cash_wallet or 0) + float(order.fee_cash_wallet or 0)
    usdt_total = float(order.pay_usdt_wallet or 0) + float(order.fee_usdt_wallet or 0)
    new_money_total = float(order.pay_new_money or 0) + float(order.fee_new_money or 0)
    
    body = f"""
    <html>
    <body>
        <h2>New Order Details</h2>
        <p><strong>Order ID:</strong> {order.id}</p>
        <p><strong>Member Name:</strong> {member.full_name or 'N/A'} ({member.email})</p>
        <p><strong>TeloX ID:</strong> {member.telox_id or 'N/A'}</p>
        <p><strong>Status:</strong> {order.status}</p>
        
        <h3>Items:</h3>
        {items_html}
        
        <h3>Payment Breakdown:</h3>
        <table border="1" cellpadding="5" cellspacing="0" style="border-collapse: collapse;">
            <thead>
                <tr style="background-color: #f2f2f2;">
                    <th>Source</th>
                    <th>Subtotal Portion</th>
                    <th>Fee</th>
                    <th>Total Charged/Expected</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td><strong>Cash Wallet</strong></td>
                    <td>${float(order.pay_cash_wallet or 0):.2f}</td>
                    <td>${float(order.fee_cash_wallet or 0):.2f} (15%)</td>
                    <td>${cash_total:.2f}</td>
                </tr>
                <tr>
                    <td><strong>USDT Wallet (On-Chain)</strong></td>
                    <td>${float(order.pay_usdt_wallet or 0):.2f}</td>
                    <td>${float(order.fee_usdt_wallet or 0):.2f} (5%)</td>
                    <td>${usdt_total:.2f}</td>
                </tr>
                <tr>
                    <td><strong>New Money (External)</strong></td>
                    <td>${float(order.pay_new_money or 0):.2f}</td>
                    <td>${float(order.fee_new_money or 0):.2f} (10%)</td>
                    <td>${new_money_total:.2f}</td>
                </tr>
                <tr style="font-weight: bold; background-color: #eaf2ff;">
                    <td>Total</td>
                    <td>${subtotal:.2f}</td>
                    <td>${total_fee:.2f}</td>
                    <td>${subtotal + total_fee:.2f}</td>
                </tr>
            </tbody>
        </table>
        
        <p style="margin-top: 20px;">
            {"<strong>Action Required:</strong> Since this order contains a 'New Money' portion, it is currently PENDING. Please verify the external payment of $" + f"{new_money_total:.2f}" + " and approve this order in the admin panel." if order.status == "PENDING" else "<strong>Automatic Processing:</strong> This order has been fully paid using wallets and processed automatically."}
        </p>
    </body>
    </html>
    """
    
    send_email("info@teloxlife.com", subject, body)
    send_email("admin@teloxlife.com", subject, body)

@app.post("/api/orders/checkout", response_model=schemas.OrderResponse)
def checkout(req: schemas.CheckoutRequest, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    total = Decimal('0')
    order = models.Order(member_id=current_user.id, total_amount=0, points_earned=0)
    db.add(order)
    db.flush()
    order_items_resp = []
    for item in req.items:
        product = db.query(models.Product).filter(models.Product.id == item.product_id).first()
        if not product: raise HTTPException(status_code=404, detail="Product not found")
        subtotal = Decimal(str(product.price)) * item.quantity
        order_item = models.OrderItem(order_id=order.id, product_id=product.id, quantity=item.quantity, unit_price=product.price, subtotal=subtotal)
        db.add(order_item)
        total += subtotal
        order_items_resp.append({"product_id": product.id, "product_name": product.name_en, "quantity": item.quantity, "unit_price": float(product.price), "subtotal": float(subtotal)})
    order.total_amount = total
    # Points program deprecated — no longer awarded on new orders.
    order.points_earned = 0

    # Read breakdown from request
    pay_new_money = Decimal(str(req.pay_new_money or 0.0))
    pay_cash_wallet = Decimal(str(req.pay_cash_wallet or 0.0))
    pay_usdt_wallet = Decimal(str(req.pay_usdt_wallet or 0.0))
    external_from_address = (getattr(req, 'external_from_address', None) or "").strip()

    # USDT maintenance guard: block ONLY on-chain USDT-wallet payments (they
    # would sweep into the drained corporate wallet). New-Money orders remain
    # allowed — they become PENDING and Admin confirms after receiving payment
    # (physical cash or external USDT to the new corporate wallet).
    if usdt_maintenance_active() and pay_usdt_wallet > 0:
        raise HTTPException(
            status_code=503,
            detail="Paying with your USDT wallet balance is temporarily paused during USDT system maintenance. "
                   "Please pay with your Cash Wallet, or place the order with the New Money option and send payment as instructed — Admin will confirm it.",
        )

    # Backward compatibility with old payment_method format
    if pay_new_money == 0 and pay_cash_wallet == 0 and pay_usdt_wallet == 0:
        if req.payment_method == "WALLET":
            pay_cash_wallet = total
        else:
            pay_new_money = total

    # Validate sum equals total
    if abs((pay_new_money + pay_cash_wallet + pay_usdt_wallet) - total) > Decimal('0.01'):
        raise HTTPException(status_code=400, detail="Payment breakdown sum does not match order subtotal")

    # Define Fee Schedule constants
    CASH_FEE_PCT = Decimal('0.15')
    CASH_TELOX_PCT = Decimal('0.10')
    CASH_CENTER_PCT = Decimal('0.05')

    USDT_FEE_PCT = Decimal('0.05')
    USDT_TELOX_PCT = Decimal('0.03')
    USDT_CENTER_PCT = Decimal('0.02')

    NEW_MONEY_FEE_PCT = Decimal('0.10')

    # Calculate fees for Cash & USDT portions
    fee_cash_wallet = pay_cash_wallet * CASH_FEE_PCT
    fee_usdt_wallet = pay_usdt_wallet * USDT_FEE_PCT
    fee_new_money = pay_new_money * NEW_MONEY_FEE_PCT

    # Validate wallet balances
    if pay_cash_wallet > 0:
        required_cash = pay_cash_wallet + fee_cash_wallet
        if current_user.cash_wallet < required_cash:
            raise HTTPException(status_code=400, detail=f"Insufficient Cash Wallet balance. Required: ${required_cash:.2f}, Available: ${current_user.cash_wallet:.2f}")

    if pay_usdt_wallet > 0:
        required_usdt = pay_usdt_wallet + fee_usdt_wallet
        if current_user.crypto_wallet < required_usdt:
            raise HTTPException(status_code=400, detail=f"Insufficient USDT Wallet balance. Required: ${required_usdt:.2f}, Available: ${current_user.crypto_wallet:.2f}")

    # Set breakdown values on order
    order.pay_new_money = pay_new_money
    order.pay_cash_wallet = pay_cash_wallet
    order.pay_usdt_wallet = pay_usdt_wallet
    # Persist external sending wallet for audit (pay_new_money flow)
    if hasattr(order, 'external_from_address'):
        try:
            order.external_from_address = external_from_address or None
        except Exception:
            pass
    order.fee_new_money = fee_new_money
    order.fee_cash_wallet = fee_cash_wallet
    order.fee_usdt_wallet = fee_usdt_wallet

    # Determine order status
    if pay_new_money > 0:
        order.status = "PENDING"
    else:
        order.status = "COMPLETED"
    db.flush()

    # Deduct balances and record transactions immediately
    if pay_cash_wallet > 0:
        current_user.cash_wallet -= (pay_cash_wallet + fee_cash_wallet)
        logic.check_rank_retention_downgrade(current_user, db)
        
        db.add(models.Transaction(
            member_id=current_user.id,
            order_id=order.id,
            tx_type='WALLET_PURCHASE',
            amount=-pay_cash_wallet,
            description=f'Repurchase Cash portion - Order #{str(order.id)[:8]}'
        ))
        
        db.add(models.Transaction(
            member_id=current_user.id,
            order_id=order.id,
            tx_type='AGENT_FEE',
            amount=-pay_cash_wallet * CASH_CENTER_PCT,
            description=f'5% Center Fee for Wallet portion'
        ))
        
        db.add(models.Transaction(
            member_id=current_user.id,
            order_id=order.id,
            tx_type='CASHOUT_COMMISSION',
            amount=-pay_cash_wallet * CASH_TELOX_PCT,
            description=f'10% TeloX Fee for Wallet portion'
        ))
        
        # Credit Center operational cost to Center Head immediately
        if current_user.center:
            center_head = db.query(models.Member).filter(
                func.lower(models.Member.center) == func.lower(current_user.center),
                models.Member.is_center_role == True
            ).first()
            if center_head:
                center_fee = pay_cash_wallet * CASH_CENTER_PCT
                center_head.cash_wallet += center_fee
                center_head.accumulated_income += center_fee
                db.add(models.Transaction(
                    member_id=center_head.id,
                    order_id=order.id,
                    tx_type='AGENT_FEE_INCOME',
                    amount=center_fee,
                    description=f'Center Operational Cost Income: ${center_fee:.2f} from {current_user.email} Cash repurchase portion ${pay_cash_wallet:.2f}'
                ))

    if pay_usdt_wallet > 0:
        current_user.crypto_wallet -= (pay_usdt_wallet + fee_usdt_wallet)
        
        # Log USDT transaction (UsdtTransaction)
        _purchase_tx = models.UsdtTransaction(
            member_id=current_user.id,
            tx_type="purchase",
            amount=pay_usdt_wallet,
            fee=fee_usdt_wallet,
            status="completed",
            to_address=CORPORATE_WALLET_ADDRESS,
            from_address=current_user.usdt_deposit_address or "user_wallet",
            description=f"USDT purchase portion - Order #{str(order.id)[:8]}"
        )
        db.add(_purchase_tx)
        db.flush()
        _purchase_tx_id = _purchase_tx.id
        
        db.add(models.Transaction(
            member_id=current_user.id,
            order_id=order.id,
            tx_type='USDT_TELOX_FEE',
            amount=-pay_usdt_wallet * USDT_TELOX_PCT,
            description=f'3% TeloX Fee for USDT portion'
        ))
        
        db.add(models.Transaction(
            member_id=current_user.id,
            order_id=order.id,
            tx_type='USDT_CENTER_FEE',
            amount=-pay_usdt_wallet * USDT_CENTER_PCT,
            description=f'2% Center Fee for USDT portion'
        ))
        
        # Credit Center operational cost to Center Head immediately
        if current_user.center:
            center_head = db.query(models.Member).filter(
                func.lower(models.Member.center) == func.lower(current_user.center),
                models.Member.is_center_role == True
            ).first()
            if center_head:
                center_fee = pay_usdt_wallet * USDT_CENTER_PCT
                center_head.cash_wallet += center_fee
                center_head.accumulated_income += center_fee
                db.add(models.Transaction(
                    member_id=center_head.id,
                    order_id=order.id,
                    tx_type='AGENT_FEE_INCOME',
                    amount=center_fee,
                    description=f'Center Operational Cost Income: ${center_fee:.2f} from {current_user.email} USDT repurchase portion ${pay_usdt_wallet:.2f}'
                ))

    # If completed immediately (no new money), run MLM process
    new_bal_info = None
    if order.status == "COMPLETED":
        logic.process_purchase(current_user, float(total), db, order=order)
        
        # Record PURCHASE transaction
        db.add(models.Transaction(
            member_id=current_user.id,
            order_id=order.id,
            tx_type='PURCHASE',
            amount=total,
            currency='USD',
            description=f'Order #{str(order.id)[:8]} - Purchase'
        ))
        
        # Capture updated balance info for response
        new_bal_info = {
            "cash_wallet": float(current_user.cash_wallet),
            "rank": current_user.rank
        }

    db.commit()

    # ── CRITICAL: Sweep actual USDT from member's on-chain wallet to corporate wallet ──
    # When a member pays with USDT wallet balance, the DB deduction above is only bookkeeping.
    # The real USDT is still sitting at the member's on-chain deposit address.
    # We MUST trigger a sweep to move the actual tokens back to the corporate wallet.
    # Only sweep if amount >= $50 to avoid wasteful TRX gas on small purchases.
    MIN_SWEEP_AMOUNT = Decimal('50.00')
    if pay_usdt_wallet > 0 and pay_usdt_wallet >= MIN_SWEEP_AMOUNT and current_user.usdt_derivation_index is not None:
        import threading, requests as _req
        _sweep_idx = current_user.usdt_derivation_index
        _sweep_url = os.getenv("WALLET_API_URL", "https://crypto.teloxlife.com")
        _sweep_amt = float(pay_usdt_wallet)
        def _run_checkout_sweep():
            try:
                _resp = _req.post(
                    f"{_sweep_url}/wallet/sweep",
                    json={"from_index": _sweep_idx, "amount": _sweep_amt},
                    timeout=120
                )
                _body = _resp.json() if _resp.ok else {}
                _tx_hash = _body.get("sweep_tx_hash") or _body.get("tx_hash")
                _swept_amount = _body.get("usdt_amount")
                print(f"[CHECKOUT SWEEP] Sweep triggered for index={_sweep_idx}, amount=${_sweep_amt}, status={_resp.status_code}, resp={_resp.text[:300]}")
                # Persist the on-chain sweep tx_hash onto the purchase record for TronGrid verification
                if _tx_hash and _purchase_tx_id:
                    try:
                        from database import SessionLocal as _SweepSessionLocal
                        _sdb = _SweepSessionLocal()
                        try:
                            _row = _sdb.query(models.UsdtTransaction).filter(models.UsdtTransaction.id == _purchase_tx_id).first()
                            if _row:
                                _row.tx_hash = str(_tx_hash)
                                if _swept_amount:
                                    _row.status = "swept"
                                _sdb.commit()
                                print(f"[CHECKOUT SWEEP] Stored sweep tx_hash {str(_tx_hash)[:16]}... on purchase record {_purchase_tx_id}")
                            else:
                                print(f"[CHECKOUT SWEEP] Purchase record {_purchase_tx_id} not found to attach tx_hash")
                        finally:
                            _sdb.close()
                    except Exception as _db_err:
                        print(f"[CHECKOUT SWEEP] Failed to persist tx_hash: {_db_err}")
            except Exception as e:
                print(f"[CHECKOUT SWEEP] Sweep failed for index={_sweep_idx}: {e}")
        threading.Thread(target=_run_checkout_sweep, daemon=True).start()
    elif pay_usdt_wallet > 0 and pay_usdt_wallet < MIN_SWEEP_AMOUNT:
        print(f"[CHECKOUT SWEEP] Skipped sweep for ${pay_usdt_wallet:.2f} (below ${MIN_SWEEP_AMOUNT} threshold)")

    # Reload current_user and refresh to get latest state
    current_user = db.query(models.Member).filter(models.Member.id == current_user.id).first()
    db.refresh(current_user)
    
    # Send email notification to admins
    try:
        send_checkout_admin_email(order, current_user, db)
    except Exception as email_err:
        print(f"Error sending checkout admin email: {email_err}")

    # Prepare response data
    resp_data = {
        "id": order.id,
        "total_amount": float(order.total_amount),
        "points_earned": order.points_earned,
        "status": order.status,
        "created_at": order.created_at,
        "items": order_items_resp,
        "pay_new_money": float(order.pay_new_money),
        "pay_cash_wallet": float(order.pay_cash_wallet),
        "pay_usdt_wallet": float(order.pay_usdt_wallet),
        "fee_new_money": float(order.fee_new_money),
        "fee_cash_wallet": float(order.fee_cash_wallet),
        "fee_usdt_wallet": float(order.fee_usdt_wallet)
    }
    if new_bal_info:
        resp_data["new_balance"] = new_bal_info
        
    return resp_data

@app.get("/api/checkout/wallet-info")
def get_checkout_wallet_info(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    from usdt_wallet import sync_paid_invoices_from_gateway
    try:
        sync_paid_invoices_from_gateway(db, member_id=current_user.id)
    except Exception as e:
        print(f"Error syncing USDT on checkout info: {e}")
        
    return {
        "maintenance": usdt_maintenance_active(),
        "cash_wallet_balance": float(current_user.cash_wallet or 0.0),
        "usdt_wallet_balance": float(current_user.crypto_wallet or 0.0),
        "fee_rates": {
            "cash_wallet": 0.15,
            "usdt_wallet": 0.05,
            "new_money": 0.10
        }
    }

@app.get("/api/admin/audit-logs")
def admin_get_audit_logs(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    logs = db.query(models.AdminLog).order_by(models.AdminLog.created_at.desc()).limit(200).all()
    return [{"admin_email": db.query(models.Member.email).filter(models.Member.id == l.admin_id).scalar(), "target_type": l.target_type, "target_id": l.target_id, "action": l.action, "new_value": l.new_value, "created_at": format_dt(l.created_at)} for l in logs]

@app.get("/api/wallet/transactions")
def get_wallet_transactions(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    # LOGIN/LOGOUT/SIGNUP/PASSWORD_RESET audit events live in member_logs, not transactions
    txs = db.query(models.Transaction).filter(
        models.Transaction.member_id == current_user.id,
        ~models.Transaction.tx_type.in_(['LOGIN', 'LOGOUT', 'SIGNUP', 'PASSWORD_RESET'])
    ).order_by(models.Transaction.created_at.desc()).limit(500).all()
    return [{"tx_type": t.tx_type, "amount": float(t.amount), "currency": t.currency or "USD", "description": t.description, "created_at": format_dt(t.created_at)} for t in txs]

@app.post("/api/network/tree")
def get_network_tree(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    def build_tree(member):
        if not member: return None
        children = db.query(models.Member).filter(models.Member.parent_id == member.id).all()
        return {
            "id": str(member.id),
            "username": member.username,
            "name": member.full_name,
            "email": member.email,
            "sales": float(member.accumulated_sales or 0),
            "income": float(member.accumulated_income),
            "left_leg_volume": float(member.left_leg_volume),
            "right_leg_volume": float(member.right_leg_volume),
            "position": member.position,
            "telox_id": member.telox_id,
            "status": member.status,
            "cash_wallet": float(member.cash_wallet),
            "usdt_wallet_address": member.usdt_wallet_address,
            "rank": member.rank,
            "parentId": str(member.parent_id) if member.parent_id else None,
            "sponsorId": str(member.sponsor_id) if member.sponsor_id else None,
            "sponsorEmail": db.query(models.Member.email).filter(models.Member.id == member.sponsor_id).scalar() if member.sponsor_id else None,
            "left_children": [build_tree(c) for c in children if c.position == 'LEFT'],
            "right_children": [build_tree(c) for c in children if c.position == 'RIGHT']
        }

    user_node = build_tree(current_user)
    
    # Root Cloud (TeloX Life)
    cloud_node = {
        "id": "system-root",
        "name": "TeloX Life",
        "email": "system@teloxlife.com",
        "is_cloud": True,
        "parentId": None,
        "left_children": [],
        "right_children": []
    }

    if current_user.parent_id:
        parent = db.query(models.Member).filter(models.Member.id == current_user.parent_id).first()
        parent_node = {
            "id": str(parent.id),
            "username": parent.username,
            "name": parent.full_name,
            "email": parent.email,
            "telox_id": parent.telox_id,
            "position": parent.position,
            "parentId": "system-root", # Virtual parent
            "left_children": [user_node] if current_user.position == 'LEFT' else [],
            "right_children": [user_node] if current_user.position == 'RIGHT' else []
        }
        cloud_node["left_children"] = [parent_node] # Always put parent under cloud for visuals
        return cloud_node
    else:
        cloud_node["left_children"] = [user_node]
        return cloud_node

@app.post("/api/admin/network/tree")
def get_admin_network_tree(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    def build_tree(member):
        if not member: return None
        children = db.query(models.Member).filter(models.Member.parent_id == member.id).all()
        return {
            "id": str(member.id), "username": member.username, "name": member.full_name, "email": member.email,
            "sales": float(member.accumulated_sales or 0), "income": float(member.accumulated_income),
            "left_leg_volume": float(member.left_leg_volume), "right_leg_volume": float(member.right_leg_volume),
            "position": member.position, "telox_id": member.telox_id, "status": member.status,
            "cash_wallet": float(member.cash_wallet), "usdt_wallet_address": member.usdt_wallet_address,
            "rank": member.rank, "parentId": str(member.parent_id) if member.parent_id else None,
            "is_admin": member.is_admin,
            "sponsorId": str(member.sponsor_id) if member.sponsor_id else None,
            "sponsorEmail": db.query(models.Member.email).filter(models.Member.id == member.sponsor_id).scalar() if member.sponsor_id else None,
            "left_children": [build_tree(c) for c in children if c.position == 'LEFT'],
            "right_children": [build_tree(c) for c in children if c.position == 'RIGHT']
        }

    roots = db.query(models.Member).filter(models.Member.parent_id == None).all()
    if len(roots) == 1:
        tree = build_tree(roots[0])
        if tree: tree["is_cloud"] = True
        return tree
    elif len(roots) > 1:
        virtual_root = {
            "id": "admin-root", "name": "TeloXLife Network", "email": "System Root", "sales": 0, "income": 0,
            "is_cloud": True,
            "left_leg_volume": 0, "right_leg_volume": 0, "position": "ROOT", "telox_id": "GLOBAL",
            "status": "active", "cash_wallet": 0, "usdt_wallet_address": "", "rank": "SYSTEM",
            "parentId": None, "left_children": [], "right_children": []
        }
        for i, r in enumerate(roots):
            tree_node = build_tree(r)
            if i % 2 == 0: virtual_root["left_children"].append(tree_node)
            else: virtual_root["right_children"].append(tree_node)
        return virtual_root
    return build_tree(current_user)

@app.get("/api/admin/orders/{order_id}")
def admin_get_order_detail(order_id: UUID, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Get comprehensive order detail with all related transactions for deep audit."""
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order: raise HTTPException(status_code=404, detail="Order not found")
    member = db.query(models.Member).filter(models.Member.id == order.member_id).first()

    # Get all order items
    items = []
    for item in order.items:
        product = db.query(models.Product).filter(models.Product.id == item.product_id).first()
        items.append({
            "product_id": item.product_id,
            "product_name": product.name_en if product else "Unknown",
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
            "subtotal": float(item.subtotal)
        })

    # Get ALL transactions linked to this order (the full distribution trail)
    txs = db.query(models.Transaction).filter(
        models.Transaction.order_id == order_id
    ).order_by(models.Transaction.created_at.asc()).all()

    transactions = []
    for t in txs:
        tx_member = db.query(models.Member).filter(models.Member.id == t.member_id).first()
        transactions.append({
            "id": str(t.id),
            "recipient": tx_member.email if tx_member else "Unknown",
            "recipient_name": tx_member.full_name if tx_member else "Unknown",
            "type": t.tx_type,
            "amount": float(t.amount),
            "currency": t.currency or "USD",
            "description": t.description,
            "created_at": format_dt(t.created_at)
        })

    return {
        "id": str(order.id),
        "member_id": str(order.member_id),
        "user_email": member.email if member else "Unknown",
        "full_name": member.full_name if member else "Unknown",
        "total_amount": float(order.total_amount),
        "points_earned": float(order.points_earned or 0),
        "status": order.status,
        "created_at": format_dt(order.created_at),
        "items": items,
        "transactions": transactions
    }

@app.post("/api/admin/orders/{order_id}")
def admin_update_order(order_id: UUID, req: schemas.OrderUpdate, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order: raise HTTPException(status_code=404, detail="Order not found")
    old_status = order.status
    order.status = req.status

    # ── COMPLETE: run MLM distribution ──────────────────────────────────
    if old_status != "COMPLETED" and req.status == "COMPLETED":
        member = db.query(models.Member).filter(models.Member.id == order.member_id).first()
        if member:
            logic.process_purchase(member, float(order.total_amount), db, order=order)
            # Record PURCHASE transaction
            db.add(models.Transaction(
                member_id=member.id,
                order_id=order_id,
                tx_type='PURCHASE',
                amount=Decimal(str(order.total_amount)),
                currency='USD',
                description=f'Order #{str(order_id)[:8]} - Purchase'
            ))

            # If there was a New Money portion, credit Center Head fee and log transactions now on completion
            if order.pay_new_money > 0:
                NEW_TELOX_PCT = Decimal('0.07')
                NEW_CENTER_PCT = Decimal('0.03')
                new_money_val = Decimal(str(order.pay_new_money))

                db.add(models.Transaction(
                    member_id=member.id,
                    order_id=order_id,
                    tx_type='NEW_MONEY_TELOX_FEE',
                    amount=-new_money_val * NEW_TELOX_PCT,
                    description=f'7% TeloX Fee for New Money portion'
                ))

                db.add(models.Transaction(
                    member_id=member.id,
                    order_id=order_id,
                    tx_type='NEW_MONEY_CENTER_FEE',
                    amount=-new_money_val * NEW_CENTER_PCT,
                    description=f'3% Center Fee for New Money portion'
                ))
                
                if member.center:
                    center_head = db.query(models.Member).filter(
                        func.lower(models.Member.center) == func.lower(member.center),
                        models.Member.is_center_role == True
                    ).first()
                    if center_head:
                        center_fee = new_money_val * NEW_CENTER_PCT
                        center_head.cash_wallet += center_fee
                        center_head.accumulated_income += center_fee
                        db.add(models.Transaction(
                            member_id=center_head.id,
                            order_id=order_id,
                            tx_type='AGENT_FEE_INCOME',
                            amount=center_fee,
                            description=f'Center Operational Cost Income: ${center_fee:.2f} from {member.email} New Money portion ${new_money_val:.2f}'
                        ))

    # ── CANCEL: reverse ALL distributions that this order generated ──────
    elif old_status == "COMPLETED" and req.status == "CANCELLED":
        member = db.query(models.Member).filter(models.Member.id == order.member_id).first()
        if member:
            purchase_amount = Decimal(str(order.total_amount))

            # 1. Roll back purchaser's accumulated_sales, current_cycle_sales & highest_purchase
            member.accumulated_sales = max(Decimal('0'), (member.accumulated_sales or Decimal('0')) - purchase_amount)
            member.current_cycle_sales = max(Decimal('0'), (member.current_cycle_sales or Decimal('0')) - purchase_amount)
            # Re-evaluate highest_purchase: set to the next highest completed order
            remaining_orders = db.query(models.Order).filter(
                models.Order.member_id == member.id,
                models.Order.status == 'COMPLETED',
                models.Order.id != order_id
            ).order_by(models.Order.total_amount.desc()).first()
            member.highest_purchase = Decimal(str(remaining_orders.total_amount)) if remaining_orders else Decimal('0')

            # Re-evaluate purchaser's own rank
            logic.check_and_update_rank(member, db)

            # 2. Roll back upline leg volumes & re-evaluate ranks
            curr = member
            while curr and curr.parent_id:
                parent = db.query(models.Member).filter(models.Member.id == curr.parent_id).first()
                if not parent:
                    break
                if curr.position == 'LEFT':
                    parent.left_leg_volume = max(Decimal('0'), (parent.left_leg_volume or Decimal('0')) - purchase_amount)
                else:
                    parent.right_leg_volume = max(Decimal('0'), (parent.right_leg_volume or Decimal('0')) - purchase_amount)
                logic.check_and_update_rank(parent, db)
                curr = parent

            # 3. Fetch ALL original positive-payout transactions for this order
            #    (skip any already-created _REVERSAL entries to avoid double-reversal)
            original_txs = db.query(models.Transaction).filter(
                models.Transaction.order_id == order_id,
                models.Transaction.amount > 0,
                ~models.Transaction.tx_type.like('%_REVERSAL')
            ).all()

            reversal_types = {
                'DAILY_DIVIDEND', 'COMMISSION', 'RANK_BONUS',
                'CENTER_BONUS', 'BRANCH_BONUS', 'COIN_AIRDROP', 'PURCHASE', 'AGENT_FEE_INCOME'
            }

            for tx in original_txs:
                if tx.tx_type not in reversal_types:
                    continue

                recipient = db.query(models.Member).filter(models.Member.id == tx.member_id).first()
                if not recipient:
                    continue

                if tx.tx_type == 'COIN_AIRDROP':
                    # Reverse coin balance
                    recipient.telox_coins = max(Decimal('0'), (recipient.telox_coins or Decimal('0')) - tx.amount)
                    db.add(models.Transaction(
                        member_id=recipient.id,
                        order_id=order_id,
                        tx_type='COIN_AIRDROP_REVERSAL',
                        amount=-tx.amount,
                        currency='COIN',
                        description=f'[ORDER CANCELLED] Coin airdrop reversed — Order #{str(order_id)[:8]}'
                    ))

                elif tx.tx_type == 'PURCHASE':
                    db.add(models.Transaction(
                        member_id=recipient.id,
                        order_id=order_id,
                        tx_type='PURCHASE_REVERSAL',
                        amount=-tx.amount,
                        currency='USD',
                        description=f'[ORDER CANCELLED] Purchase reversed — Order #{str(order_id)[:8]}'
                    ))

                else:
                    # Cash payout types: deduct from recipient wallet & income counters
                    recipient.cash_wallet = (recipient.cash_wallet or Decimal('0')) - tx.amount
                    recipient.accumulated_income = (recipient.accumulated_income or Decimal('0')) - tx.amount
                    recipient.current_cycle_income = max(Decimal('0.00'), (recipient.current_cycle_income or Decimal('0')) - tx.amount)
                    db.add(models.Transaction(
                        member_id=recipient.id,
                        order_id=order_id,
                        tx_type=f'{tx.tx_type}_REVERSAL',
                        amount=-tx.amount,
                        currency='USD',
                        description=f'[ORDER CANCELLED] {tx.tx_type} reversed — Order #{str(order_id)[:8]} | Original: {tx.description}'
                    ))

            # 4. Handle wallet refunds
            if (order.pay_cash_wallet or 0) > 0 or (order.pay_usdt_wallet or 0) > 0:
                if (order.pay_cash_wallet or 0) > 0:
                    refund_amt = Decimal(str(order.pay_cash_wallet)) + Decimal(str(order.fee_cash_wallet))
                    member.cash_wallet = (member.cash_wallet or Decimal('0')) + refund_amt
                    db.add(models.Transaction(
                        member_id=member.id,
                        order_id=order_id,
                        tx_type='WALLET_REFUND',
                        amount=refund_amt,
                        currency='USD',
                        description=f'[ORDER CANCELLED] Cash wallet refund for Order #{str(order_id)[:8]} — ${refund_amt:.2f} returned'
                    ))
                if (order.pay_usdt_wallet or 0) > 0:
                    refund_amt = Decimal(str(order.pay_usdt_wallet)) + Decimal(str(order.fee_usdt_wallet))
                    member.crypto_wallet = (member.crypto_wallet or Decimal('0')) + refund_amt
                    db.add(models.UsdtTransaction(
                        member_id=member.id,
                        tx_type="refund",
                        amount=refund_amt,
                        fee=Decimal("0.00"),
                        status="completed",
                        description=f"USDT refund portion + fee for cancelled Order #{str(order_id)[:8]}"
                    ))
            else:
                # Fallback for old orders before multi-source fields
                wallet_purchase_tx = db.query(models.Transaction).filter(
                    models.Transaction.order_id == order_id,
                    models.Transaction.tx_type == 'WALLET_PURCHASE'
                ).first()
                if wallet_purchase_tx:
                    agent_fee_tx = db.query(models.Transaction).filter(
                        models.Transaction.order_id == order_id,
                        models.Transaction.tx_type == 'AGENT_FEE'
                    ).first()
                    cashout_tx = db.query(models.Transaction).filter(
                        models.Transaction.order_id == order_id,
                        models.Transaction.tx_type == 'CASHOUT_COMMISSION'
                    ).first()
                    total_deducted = abs(wallet_purchase_tx.amount)
                    if agent_fee_tx:
                        total_deducted += abs(agent_fee_tx.amount)
                    if cashout_tx:
                        total_deducted += abs(cashout_tx.amount)
                    member.cash_wallet = (member.cash_wallet or Decimal('0')) + total_deducted
                    db.add(models.Transaction(
                        member_id=member.id,
                        order_id=order_id,
                        tx_type='WALLET_REFUND',
                        amount=total_deducted,
                        currency='USD',
                        description=f'[ORDER CANCELLED] Wallet refund for Order #{str(order_id)[:8]} — ${total_deducted:.2f} returned'
                    ))
                else:
                    # Standard (non-wallet) order — just log the cancellation for the member's view
                    db.add(models.Transaction(
                        member_id=member.id,
                        order_id=order_id,
                        tx_type='ORDER_CANCELLED',
                        amount=-purchase_amount,
                        currency='USD',
                        description=f'[ORDER CANCELLED] Order #{str(order_id)[:8]} — ${purchase_amount:.2f} voided by admin'
                    ))

            # 5. Notify the purchaser
            db.add(models.Notification(
                member_id=member.id,
                title='Order Cancelled',
                content=(
                    f'Your order #{str(order_id)[:8]} for ${purchase_amount:.2f} has been cancelled by the admin. '
                    f'All associated commissions, bonuses, and dividends have been reversed.'
                )
            ))

    db.add(models.AdminLog(
        admin_id=current_user.id,
        target_type='ORDER',
        target_id=str(order_id),
        action='UPDATE_STATUS',
        old_value=old_status,
        new_value=req.status
    ))
    db.commit()
    return {"message": "Order status updated"}

@app.post("/api/admin/users/{user_id}/placement")
def update_user_placement(user_id: UUID, req: schemas.PlacementUpdate, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    is_admin_user = crud.is_admin(current_user)
    if not is_admin_user:
        raise HTTPException(status_code=403, detail="Unauthorized: Only Administrators can update user placements.")

    target_user = db.query(models.Member).filter(models.Member.id == user_id).first()
    if not target_user: raise HTTPException(status_code=404, detail="User not found")

    target_user.parent_id = req.parent_id
    target_user.placement_id = req.parent_id
    target_user.upline_id = req.parent_id
    target_user.position = req.position

    db.add(models.AdminLog(
        admin_id=current_user.id,
        target_type='MEMBER',
        target_id=str(user_id),
        action='ADMIN_PLACEMENT' if is_admin_user else 'MEMBER_PLACEMENT',
        new_value=f"{'Admin' if is_admin_user else 'Member'} {current_user.email} moved {target_user.email} to {req.position} under parent {req.parent_id}"
    ))
    db.commit()
    return {"message": "Placement updated"}

@app.patch("/api/admin/users/{user_id}", response_model=schemas.MemberResponse)
def admin_patch_user(user_id: UUID, req: schemas.MemberUpdate, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    target_user = db.query(models.Member).filter(models.Member.id == user_id).first()
    if not target_user: raise HTTPException(status_code=404, detail="User not found")

    changes = []
    if req.username is not None:
        new_username = req.username.strip()
        if new_username != target_user.username:
            if new_username != "":
                import re
                if not re.match(r'^[a-zA-Z0-9_]+$', new_username):
                    raise HTTPException(status_code=400, detail="Username must be alphanumeric (letters, numbers, and underscores only).")
                if len(new_username) < 4:
                    raise HTTPException(status_code=400, detail="Username must be 4 characters or longer.")
                existing = db.query(models.Member).filter(models.Member.username == new_username).first()
                if existing and existing.id != target_user.id:
                    raise HTTPException(status_code=400, detail="This username is already taken by another user.")
            else:
                new_username = None
            changes.append(f"username: {target_user.username} -> {new_username}")
            target_user.username = new_username

    if req.full_name is not None:
        changes.append(f"full_name: {target_user.full_name} -> {req.full_name}")
        target_user.full_name = req.full_name
    if req.rank is not None:
        changes.append(f"rank: {target_user.rank} -> {req.rank}")
        target_user.rank = req.rank
    if req.cash_wallet is not None:
        changes.append(f"cash_wallet: {target_user.cash_wallet} -> {req.cash_wallet}")
        target_user.cash_wallet = req.cash_wallet
    if req.is_center_role is not None:
        changes.append(f"is_center_role: {target_user.is_center_role} -> {req.is_center_role}")
        target_user.is_center_role = req.is_center_role
    if req.is_branch_role is not None:
        changes.append(f"is_branch_role: {target_user.is_branch_role} -> {req.is_branch_role}")
        target_user.is_branch_role = req.is_branch_role
    if req.center is not None:
        changes.append(f"center: {target_user.center} -> {req.center}")
        target_user.center = req.center
    if req.branch is not None:
        changes.append(f"branch: {target_user.branch} -> {req.branch}")
        target_user.branch = req.branch
    if req.email is not None:
        if req.email != target_user.email:
            existing = db.query(models.Member).filter(models.Member.email == req.email).first()
            if existing:
                raise HTTPException(status_code=400, detail="Email already registered")
            changes.append(f"email: {target_user.email} -> {req.email}")
            target_user.email = req.email
    if req.password is not None and req.password != "":
        changes.append("password: [updated]")
        target_user.hashed_password = auth.get_password_hash(req.password)

    if req.sponsor_id is not None:
        val = req.sponsor_id
        if isinstance(val, str):
            val = val.strip()
            if "(" in val:
                val = val.split("(")[0].strip()
            
        if val == "" or val is None:
            new_sponsor_id = None
            sponsor_member = None
        else:
            sponsor_member = None
            try:
                parsed_uuid = UUID(val) if isinstance(val, str) else val
                sponsor_member = db.query(models.Member).filter(models.Member.id == parsed_uuid).first()
            except ValueError:
                pass
            
            if not sponsor_member and isinstance(val, str):
                sponsor_member = db.query(models.Member).filter(
                    (models.Member.email.ilike(val)) | (models.Member.telox_id.ilike(val))
                ).first()
                
            if not sponsor_member:
                raise HTTPException(status_code=400, detail=f"Sponsor '{req.sponsor_id}' not found")
            new_sponsor_id = sponsor_member.id

        if sponsor_member and sponsor_member.id == target_user.id:
            raise HTTPException(status_code=400, detail="A member cannot be their own sponsor")

        if target_user.sponsor_id != new_sponsor_id:
            old_val_email = db.query(models.Member.email).filter(models.Member.id == target_user.sponsor_id).scalar() if target_user.sponsor_id else "None"
            new_val_email = sponsor_member.email if sponsor_member else "None"
            changes.append(f"sponsor: {old_val_email} -> {new_val_email}")
            target_user.sponsor_id = new_sponsor_id

    # ── Handle Upline (parent_id / upline_id / placement_id) update ──
    if req.upline_id is not None:
        val = req.upline_id
        if isinstance(val, str):
            val = val.strip()
            if "(" in val:
                val = val.split("(")[0].strip()

        if val == "" or val is None:
            new_upline_id = None
            upline_member = None
        else:
            upline_member = None
            try:
                parsed_uuid = UUID(val) if isinstance(val, str) else val
                upline_member = db.query(models.Member).filter(models.Member.id == parsed_uuid).first()
            except ValueError:
                pass

            if not upline_member and isinstance(val, str):
                upline_member = db.query(models.Member).filter(
                    (models.Member.email.ilike(val)) |
                    (models.Member.telox_id.ilike(val)) |
                    (models.Member.username.ilike(val))
                ).first()

            if not upline_member:
                raise HTTPException(status_code=400, detail=f"Upline '{req.upline_id}' not found")
            new_upline_id = upline_member.id

        if upline_member and upline_member.id == target_user.id:
            raise HTTPException(status_code=400, detail="A member cannot be their own upline")

        if target_user.parent_id != new_upline_id:
            old_val_email = db.query(models.Member.email).filter(models.Member.id == target_user.parent_id).scalar() if target_user.parent_id else "None"
            new_val_email = upline_member.email if upline_member else "None"
            changes.append(f"upline: {old_val_email} -> {new_val_email}")
            target_user.parent_id = new_upline_id
            target_user.upline_id = new_upline_id
            target_user.placement_id = new_upline_id

    # ── Handle Position update ──
    if req.position is not None:
        new_position = req.position.strip().upper()
        if new_position and new_position in ('LEFT', 'RIGHT'):
            if target_user.position != new_position:
                changes.append(f"position: {target_user.position} -> {new_position}")
                target_user.position = new_position

    if changes:
        db.add(models.AdminLog(
            admin_id=current_user.id,
            target_type='MEMBER',
            target_id=str(user_id),
            action='UPDATE_PROFILE',
            new_value=" | ".join(changes)
        ))

    db.commit()
    db.refresh(target_user)
    return target_user

@app.post("/api/admin/users/{user_id}/impersonate")
def admin_impersonate_member(user_id: UUID, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Generate a member-scoped JWT so an admin can temporarily operate as the member
    (view their dashboard, enter orders, etc.) for support/QA."""
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    target = db.query(models.Member).filter(models.Member.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Member not found")
    if target.is_admin:
        raise HTTPException(status_code=400, detail="Cannot impersonate another admin")
    if getattr(target, "is_frozen", False):
        raise HTTPException(status_code=400, detail="Cannot impersonate a frozen member")
    token = auth.create_access_token(data={"sub": target.email})
    db.add(models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(target.id),
        action="IMPERSONATE_MEMBER",
        new_value=f"Generated impersonation token for {target.email} ({target.telox_id})"
    ))
    db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "member": {
            "id": str(target.id),
            "email": target.email,
            "telox_id": target.telox_id,
            "full_name": target.full_name,
            "center": target.center,
            "branch": target.branch,
        },
    }

@app.put("/api/profile/wallet-address")
def update_wallet_address(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    address = req.get("usdt_wallet_address", "").strip()
    _is_bep = is_valid_evm_address(address)
    _is_trc = is_valid_trc20(address)
    if not _is_trc and not _is_bep:
        raise HTTPException(status_code=400, detail="Invalid USDT wallet address format. Use TRC-20 (T...) or BEP-20 (0x...).")
    if _is_bep:
        current_user.usdt_bep20_wallet_address = address
        current_user.usdt_bep20_wallet_status = "APPROVED"
        db.commit()
        return {"message": "External BEP-20 wallet address updated", "usdt_wallet_address": current_user.usdt_bep20_wallet_address, "network": "BEP-20"}
    current_user.usdt_wallet_address = address
    current_user.usdt_wallet_status = "APPROVED"
    db.commit()
    return {"message": "External TRC-20 wallet address updated", "usdt_wallet_address": current_user.usdt_wallet_address, "network": "TRC-20"}

@app.post("/api/profile/request-wallet-address")
def request_wallet_address(req: dict = Body(default={}), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    from usdt_wallet import (
        get_or_create_wallet, allocate_issuance_gas,
        CORPORATE_TRC20_RECEIVE_ADDRESS, CORPORATE_BEP20_RECEIVE_ADDRESS,
        WALLET_ISSUANCE_TOTAL, WALLET_ISSUANCE_HOUSE_FEE,
        WALLET_ISSUANCE_GAS_USD, WALLET_ISSUANCE_USDT_CREDIT,
    )
    network = str(req.get("network") or "").strip().upper() or "TRC-20"
    if network not in ("TRC-20", "BEP-20"):
        raise HTTPException(status_code=400, detail="Invalid network. Choose 'TRC-20' or 'BEP-20'.")

    # ── Determine existing wallet state on the requested network ──
    if network == "BEP-20":
        corp_addr = CORPORATE_BEP20_RECEIVE_ADDRESS
        wallet_status_field = "usdt_bep20_wallet_status"
        wallet_addr_field = "usdt_bep20_wallet_address"
        existing_addr = (current_user.usdt_bep20_deposit_address or "").strip()
    else:
        corp_addr = CORPORATE_TRC20_RECEIVE_ADDRESS
        wallet_status_field = "usdt_wallet_status"
        wallet_addr_field = "usdt_wallet_address"
        existing_addr = (current_user.usdt_deposit_address or "").strip()

    # A member who ever held a platform wallet (either network, old/frozen/attacked
    # or retired) qualifies for a FREE re-issue — incident remediation. We never
    # double-charge members for our security fault.
    had_prior_wallet = bool(
        (current_user.usdt_deposit_address or "").strip()
        or (current_user.usdt_bep20_deposit_address or "").strip()
    )

    # Existing pending issuance request should be surfaced instead of duplicated
    # (scoped to the requested network so a pending BEP-20 doesn't hijack a TRC-20 request)
    pending_reqs = db.query(models.WalletIssuanceRequest).filter(
        models.WalletIssuanceRequest.member_id == current_user.id,
        models.WalletIssuanceRequest.status.in_(["PENDING_DEPOSIT", "DEPOSIT_RECEIVED"])
    ).all()
    existing_req = next((r for r in pending_reqs if (r.network or "TRC-20") == network), None)
    if existing_req:
        return {
            "message": "Your USDT wallet issuance request is pending approval. Please send USDT to the corporate wallet to complete your request.",
            "usdt_wallet_status": getattr(current_user, wallet_status_field) or "REQUESTED",
            "network": existing_req.network or "TRC-20",
            "corporate_wallet_address": CORPORATE_BEP20_RECEIVE_ADDRESS if (existing_req.network or "TRC-20") == "BEP-20" else CORPORATE_TRC20_RECEIVE_ADDRESS,
            "amount_required": float(existing_req.expected_amount or WALLET_ISSUANCE_TOTAL),
            "request_status": existing_req.status,
            "external_from_address": existing_req.external_from_address
        }

    # A current, ACTIVE wallet on this network is already usable — return it no-op,
    # BUT only when it is a post-incident ("new") wallet. Wallets issued/re-created
    # with legacy derivation indices (<1000) and no WALLET_REPLACED record are
    # treated as not-yet-reissued so the member falls through to the FREE Path-B
    # re-issue below instead of being stuck in an invisible-wallet toast loop.
    if existing_addr and getattr(current_user, wallet_status_field) == "APPROVED":
        _replaced_tx = db.query(models.Transaction).filter(
            models.Transaction.member_id == current_user.id,
            models.Transaction.tx_type == "WALLET_REPLACED",
            models.Transaction.description.like(f"%{network}%"),
        ).first()
        _idx_field = "usdt_bep20_derivation_index" if network == "BEP-20" else "usdt_derivation_index"
        _cur_idx = getattr(current_user, _idx_field)
        if _replaced_tx is not None or (_cur_idx is not None and _cur_idx >= 1000):
            return {
                "message": "Your USDT wallet is already active on this network.",
                "usdt_wallet_status": "APPROVED",
                "network": network,
                "deposit_address": existing_addr,
                "address": (getattr(current_user, wallet_addr_field) or "").strip() or existing_addr,
            }
        # Legacy/pre-incident wallet still attached: continue to free re-issue.

    invoice_id = f"member-{current_user.id}-bep20" if network == "BEP-20" else f"member-{current_user.id}"
    try:
        result = get_or_create_wallet(invoice_id, network=network)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to generate wallet: {e}")
    address = result.get("address")
    idx = result.get("derivation_index")
    if not address:
        raise HTTPException(status_code=502, detail="Wallet gateway returned no address")

    new_wallet = {
        "address": address,
        "derivation_index": idx,
        "network": network,
    }

    # ── PATH B — Free re-issue for members who held a wallet before the incident ──
    if had_prior_wallet:
        # Re-issue BOTH networks if they existed (full security upgrade)
        networks_to_reissue = []
        if (current_user.usdt_deposit_address or "").strip():
            networks_to_reissue.append("TRC-20")
        if (current_user.usdt_bep20_deposit_address or "").strip():
            networks_to_reissue.append("BEP-20")

        # If member only requests one network but has both, re-issue both
        # If member only has one, re-issue that one
        if network not in networks_to_reissue:
            networks_to_reissue.append(network)

        first = True
        for net in networks_to_reissue:
            if net == "BEP-20":
                corp_addr = CORPORATE_BEP20_RECEIVE_ADDRESS
                wallet_status_field = "usdt_bep20_wallet_status"
                wallet_addr_field = "usdt_bep20_wallet_address"
                existing_addr = (current_user.usdt_bep20_deposit_address or "").strip()
            else:
                corp_addr = CORPORATE_TRC20_RECEIVE_ADDRESS
                wallet_status_field = "usdt_wallet_status"
                wallet_addr_field = "usdt_wallet_address"
                existing_addr = (current_user.usdt_deposit_address or "").strip()

            # Use a unique invoice_id to force generation of a NEW address (not the old one)
            # This ensures the re-issue actually creates a new address with a new derivation index
            import time
            reissue_suffix = f"reissue-{net}-{int(time.time())}"
            invoice_id = f"member-{current_user.id}-{reissue_suffix}" if net == "BEP-20" else f"member-{current_user.id}-{reissue_suffix}"
            result = get_or_create_wallet(invoice_id, network=net)
            address = result.get("address")
            idx = result.get("derivation_index")
            if not address:
                continue

            old_addr = existing_addr
            reissued = bool(old_addr) and old_addr != address

            if reissued:
                old_status = getattr(current_user, wallet_status_field) or "none"
                db.add(models.AdminLog(
                    admin_id=current_user.id, target_type="MEMBER", target_id=str(current_user.id),
                    action="WALLET_FREEZE_ARCHIVED",
                    new_value=f"{net} deposit wallet {old_addr} (status {old_status}) frozen & archived due to the 2026-08-18 incident; replaced by new wallet {address}."
                ))
                db.add(models.Transaction(
                    member_id=current_user.id,
                    tx_type="WALLET_REPLACED",
                    amount=0,
                    currency="USD",
                    description=f"Wallet replaced: old {net} address {old_addr} frozen/archived -> new address {address}."
                ))

            if net == "BEP-20":
                current_user.usdt_bep20_deposit_address = address
                current_user.usdt_bep20_wallet_address = address
                current_user.usdt_bep20_wallet_status = "APPROVED"
                current_user.usdt_bep20_derivation_index = idx
            else:
                current_user.usdt_deposit_address = address
                current_user.usdt_wallet_address = address
                current_user.usdt_wallet_status = "APPROVED"
                current_user.usdt_derivation_index = idx
            current_user.usdt_wallet_network = net

            if first:
                current_user.crypto_wallet = (Decimal(str(current_user.crypto_wallet or 0)) + WALLET_ISSUANCE_USDT_CREDIT).quantize(Decimal("0.000001"))
                first = False

            gas_result = None
            try:
                gas_result = allocate_issuance_gas(current_user, db, network=net)
            except HTTPException as ge:
                gas_result = {"success": False, "error": ge.detail}

            db.add(models.Notification(
                member_id=current_user.id,
                title="New USDT Wallet Ready — Old Wallet Replaced & Frozen",
                content=f"Your previous {net} wallet was replaced with a NEW wallet due to the security upgrade. The old address is frozen. Your new deposit address is: {address}"
            ))

        db.commit()

        return {
            "message": "Your USDT wallet has been replaced with a NEW wallet!! The old wallet is frozen and archived.",
            "usdt_wallet_status": "APPROVED",
            "network": network,
            "deposit_address": address,
            "address": address,
            "derivation_index": idx,
            "replaced": True,
            "old_address": old_addr,
            "gas_setup": gas_result,
            "free_reissue": True,
        }

    # ── PATH A — Fresh member issuance (business rule 2026-08-23) ──
    # Cash Wallet >= $500  -> instant FREE issuance, nothing deducted.
    # Cash Wallet <  $500  -> full $110 USDT external deposit required, confirmed before issue.
    cash_balance = Decimal(str(current_user.cash_wallet or 0))
    WALLET_ISSUANCE_CASH_GATE = Decimal("500.00")
    cash_gate_met = cash_balance >= WALLET_ISSUANCE_CASH_GATE

    if cash_gate_met:
        # Gate met → issue immediately at NO charge (gas still funded on-chain).
        current_user.crypto_wallet = (Decimal(str(current_user.crypto_wallet or 0)) + WALLET_ISSUANCE_USDT_CREDIT).quantize(Decimal("0.000001"))
        if network == "BEP-20":
            current_user.usdt_bep20_deposit_address = address
            current_user.usdt_bep20_wallet_address = address
            current_user.usdt_bep20_wallet_status = "APPROVED"
            current_user.usdt_bep20_derivation_index = idx
        else:
            current_user.usdt_deposit_address = address
            current_user.usdt_wallet_address = address
            current_user.usdt_wallet_status = "APPROVED"
            current_user.usdt_derivation_index = idx
        current_user.usdt_wallet_network = network

        db.add(models.Transaction(
            member_id=current_user.id,
            tx_type="WALLET_ISSUANCE",
            amount=-float(WALLET_ISSUANCE_TOTAL),
            currency="USD",
            description=f"FREE USDT ({network}) wallet issuance (Cash ${float(cash_balance):.2f} >= $500 gate, nothing deducted). +${float(WALLET_ISSUANCE_USDT_CREDIT):.2f} USDT credit + ${float(WALLET_ISSUANCE_GAS_USD):.2f} gas funded. New address: {address}"
        ))
        db.add(models.AdminLog(
            admin_id=current_user.id, target_type="MEMBER", target_id=str(current_user.id),
            action="AUTO_GENERATE_USDT_WALLET",
            new_value=f"USDT ({network}) wallet issued FREE (cash ${float(cash_balance):.2f} >= $500 gate; no deduction; +${float(WALLET_ISSUANCE_USDT_CREDIT):.2f} USDT ledger; ${float(WALLET_ISSUANCE_GAS_USD):.2f} gas): {address}"
        ))
        db.commit()

        gas_result = None
        try:
            gas_result = allocate_issuance_gas(current_user, db, network=network)
        except HTTPException as ge:
            gas_result = {"success": False, "error": ge.detail}

        db.add(models.Notification(
            member_id=current_user.id,
            title="USDT Wallet Activated",
            content=f"Your TeloxLife USDT ({network}) wallet has been created. ${float(WALLET_ISSUANCE_USDT_CREDIT):.2f} was credited to your USDT wallet and ${float(WALLET_ISSUANCE_GAS_USD):.0f} in {('BNB' if network == 'BEP-20' else 'TRX')} gas was funded on-chain. Deposit address: {address}"
        ))
        db.commit()

        return {
            "message": "USDT wallet issued FREE (Cash Wallet ≥ $500)! $50 USDT credited + $50 gas funded on-chain.",
            "usdt_wallet_status": "APPROVED",
            "network": network,
            "deposit_address": address,
            "address": address,
            "derivation_index": idx,
            "gas_setup": gas_result,
        }

    # Below the $500 gate → require FULL $110 USDT external deposit, confirmed before issue.
    external_from = str(req.get("external_from_address") or "").strip()
    if network == "BEP-20":
        valid_ext = bool(external_from) and external_from.startswith("0x") and len(external_from) == 42
        addr_type_label = "BEP-20 (0x...) address"
    else:
        valid_ext = bool(external_from) and len(external_from) == 34 and external_from[0] == "T"
        addr_type_label = "TRC-20 (T...) address"
    if not valid_ext:
        raise HTTPException(
            status_code=400,
            detail=f"Your Cash Wallet (${float(cash_balance):.2f}) is below the $500 instant-issuance gate. Please enter the external {addr_type_label} you will send the full ${float(WALLET_ISSUANCE_TOTAL):.0f} USDT from."
        )
    if external_from.lower() == corp_addr.lower():
        raise HTTPException(status_code=400, detail="You cannot use the TeloX corporate wallet as the source address.")

    issuance_req = models.WalletIssuanceRequest(
        member_id=current_user.id,
        status="PENDING_DEPOSIT",
        network=network,
        expected_amount=WALLET_ISSUANCE_TOTAL,
        credited_amount=WALLET_ISSUANCE_USDT_CREDIT,
        fee_amount=WALLET_ISSUANCE_HOUSE_FEE,
        external_from_address=external_from
    )
    db.add(issuance_req)
    setattr(current_user, wallet_status_field, "REQUESTED")
    current_user.usdt_wallet_network = network
    db.add(models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(current_user.id),
        action="REQUEST_USDT_WALLET",
        new_value=f"New USDT ({network}) wallet requested (cash ${float(cash_balance):.2f} < $500 gate). Full ${float(WALLET_ISSUANCE_TOTAL):.0f} USDT expected from {external_from} to corporate {corp_addr}. Transfer memo must include member name/email."
    ))
    db.add(models.Notification(
        member_id=current_user.id,
        title="USDT Wallet Issuance Requested",
        content=f"Send ${float(WALLET_ISSUANCE_TOTAL):.2f} USDT ({network}) to the TeloX corporate wallet {corp_addr} from your external wallet ({external_from}). IMPORTANT: include your name/email in the transfer memo. Once verified, ${float(WALLET_ISSUANCE_USDT_CREDIT):.0f} USDT is credited and ${float(WALLET_ISSUANCE_GAS_USD):.0f} in {('BNB' if network == 'BEP-20' else 'TRX')} gas is funded on-chain."
    ))
    db.commit()

    return {
        "message": f"USDT wallet issuance requested. Send ${float(WALLET_ISSUANCE_TOTAL):.2f} USDT ({network}) from your external wallet to the corporate wallet (memo: your name/email) to complete your $110 wallet setup.",
        "usdt_wallet_status": "REQUESTED",
        "network": network,
        "corporate_wallet_address": corp_addr,
        "amount_required": float(shortfall),
        "external_from_address": external_from,
        "request_status": "PENDING_DEPOSIT"
    }

@app.post("/api/admin/users/{user_id}/approve-wallet")
def approve_wallet_request(user_id: UUID, req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    target_user = db.query(models.Member).filter(models.Member.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    address = req.get("usdt_wallet_address", "").strip()
    _is_bep = is_valid_evm_address(address)
    _is_trc = is_valid_trc20(address)
    if not _is_trc and not _is_bep:
        raise HTTPException(status_code=400, detail="Invalid USDT wallet address format (TRC-20 T... or BEP-20 0x...)")
    if _is_bep:
        target_user.usdt_bep20_deposit_address = address
        target_user.usdt_bep20_wallet_address = address
        target_user.usdt_bep20_wallet_status = "APPROVED"
    else:
        target_user.usdt_deposit_address = address
        target_user.usdt_wallet_address = address
        target_user.usdt_wallet_status = "APPROVED"
    
    # Audit log
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(target_user.id),
        action="APPROVE_USDT_WALLET",
        new_value=f"USDT wallet approved: {address}"
    )
    db.add(admin_log)
    
    # Notify member
    notification = models.Notification(
        member_id=target_user.id,
        title="USDT Wallet Approved",
        content=f"Your registered USDT wallet address has been approved. Address: {address}"
    )
    db.add(notification)
    db.commit()
    return {"message": "Wallet address approved and updated", "usdt_wallet_address": address}

@app.post("/api/admin/users/{user_id}/reject-wallet")
def reject_wallet_request(user_id: UUID, req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    target_user = db.query(models.Member).filter(models.Member.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
        
    reason = req.get("reason", "").strip() or "No reason provided"
    target_user.usdt_wallet_status = "REJECTED"
    target_user.usdt_bep20_wallet_status = "REJECTED"

    # Cancel any pending wallet-issuance request so the member can re-apply
    pending_reqs = db.query(models.WalletIssuanceRequest).filter(
        models.WalletIssuanceRequest.member_id == target_user.id,
        models.WalletIssuanceRequest.status.in_(["PENDING_DEPOSIT", "DEPOSIT_RECEIVED"])
    ).all()
    for r in pending_reqs:
        r.status = "CANCELLED"
    
    # Audit log
    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(target_user.id),
        action="REJECT_USDT_WALLET",
        new_value=f"USDT wallet request rejected. Reason: {reason}"
    )
    db.add(admin_log)
    
    # Notify member
    notification = models.Notification(
        member_id=target_user.id,
        title="USDT Wallet Request Rejected",
        content=f"Your request for a USDT wallet has been rejected. Reason: {reason}"
    )
    db.add(notification)
    db.commit()
    return {"message": "Wallet request rejected successfully"}


@app.post("/api/admin/users/{user_id}/freeze")
def freeze_member(user_id: UUID, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    target_user = db.query(models.Member).filter(models.Member.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    target_user.is_frozen = True

    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(target_user.id),
        action="FREEZE_MEMBER",
        new_value="Account frozen"
    )
    db.add(admin_log)
    notification = models.Notification(
        member_id=target_user.id,
        title="Account Frozen",
        content="Your account has been temporarily frozen. You cannot make withdrawals or request payouts until this is lifted. Contact support for details."
    )
    db.add(notification)
    db.commit()
    return {"message": "Member frozen successfully", "is_frozen": True}

@app.post("/api/admin/users/{user_id}/unfreeze")
def unfreeze_member(user_id: UUID, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    target_user = db.query(models.Member).filter(models.Member.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    target_user.is_frozen = False

    admin_log = models.AdminLog(
        admin_id=current_user.id,
        target_type="MEMBER",
        target_id=str(target_user.id),
        action="UNFREEZE_MEMBER",
        new_value="Account unfrozen"
    )
    db.add(admin_log)
    notification = models.Notification(
        member_id=target_user.id,
        title="Account Unfrozen",
        content="Your account has been unfrozen. You can now make withdrawals and request payouts again."
    )
    db.add(notification)
    db.commit()
    return {"message": "Member unfrozen successfully", "is_frozen": False}


@app.post("/api/profile/upload-avatar")
def upload_avatar(file: UploadFile = File(...), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    uploads_dir = os.path.join(FRONTEND_DIR, "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    ext = os.path.splitext(file.filename)[1]
    if not ext:
        ext = ".jpg"
    filename = f"avatar_{current_user.id}_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(uploads_dir, filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not save file: {str(e)}")
    avatar_url = f"/uploads/{filename}"
    current_user.thumbnail_url = avatar_url
    db.commit()
    db.refresh(current_user)
    return {"thumbnail_url": avatar_url}


@app.get("/incentive_guide.html")
def serve_incentive_guide():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide.html"), media_type="text/html")

@app.get("/incentive_guide_ko.html")
def serve_incentive_guide_ko():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_ko.html"), media_type="text/html")

@app.get("/incentive_guide_es.html")
def serve_incentive_guide_es():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_es.html"), media_type="text/html")

@app.get("/incentive_guide_zh.html")
def serve_incentive_guide_zh():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_zh.html"), media_type="text/html")

@app.get("/incentive_guide_ja.html")
def serve_incentive_guide_ja():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_ja.html"), media_type="text/html")

@app.get("/incentive_guide_fr.html")
def serve_incentive_guide_fr():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_fr.html"), media_type="text/html")

@app.get("/incentive_guide.pdf")
def serve_incentive_guide_pdf():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide.pdf"), media_type="application/pdf")

@app.get("/incentive_guide_ko.pdf")
def serve_incentive_guide_ko_pdf():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_ko.pdf"), media_type="application/pdf")

@app.get("/incentive_guide_es.pdf")
def serve_incentive_guide_es_pdf():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_es.pdf"), media_type="application/pdf")

@app.get("/incentive_guide_zh.pdf")
def serve_incentive_guide_zh_pdf():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_zh.pdf"), media_type="application/pdf")

@app.get("/incentive_guide_ja.pdf")
def serve_incentive_guide_ja_pdf():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_ja.pdf"), media_type="application/pdf")

@app.get("/incentive_guide_fr.pdf")
def serve_incentive_guide_fr_pdf():
    return FileResponse(os.path.join(FRONTEND_DIR, "incentive_guide_fr.pdf"), media_type="application/pdf")

@app.get("/api/products")
def get_products(db: Session = Depends(database.get_db)):
    products = db.query(models.Product).all()
    return [{"id": str(p.id), "name_en": p.name_en, "name_ko": p.name_ko, "description": p.description, "price": float(p.price), "m_volume": float(p.m_volume)} for p in products]

@app.post("/api/admin/products")
def admin_create_product(req: schemas.ProductCreate, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    product = models.Product(name_en=req.name_en, name_ko=req.name_ko, description=req.description, price=req.price, m_volume=req.m_volume)
    db.add(product)
    db.commit()
    return {"message": "Product created", "id": product.id}

@app.post("/api/admin/products/{product_id}")
def admin_update_product(product_id: int, req: schemas.ProductUpdate, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if req.name_en is not None: product.name_en = req.name_en
    if req.name_ko is not None: product.name_ko = req.name_ko
    if req.description is not None: product.description = req.description
    if req.price is not None: product.price = req.price
    if req.m_volume is not None: product.m_volume = req.m_volume
    db.commit()
    return {"message": "Product updated"}

@app.get("/api/orders", response_model=List[schemas.OrderResponse])
def get_orders(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    orders = db.query(models.Order).filter(models.Order.member_id == current_user.id).order_by(models.Order.created_at.desc()).all()
    return orders

@app.post("/api/admin/products/upload")
async def upload_product_image(file: UploadFile = File(...), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    file_ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    file_name = f"{uuid.uuid4()}.{file_ext}"

    # Use Cloud Storage instead of local filesystem
    image_url = await storage.storage_provider.upload_file(file, file_name)

    return {"image_url": image_url}

@app.post("/api/admin/transactions")
def get_admin_transactions(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    tx_type = req.get("tx_type")
    query = db.query(models.Transaction)
    if tx_type and tx_type != "ALL":
        query = query.filter(models.Transaction.tx_type == tx_type)
    
    txs = query.order_by(models.Transaction.created_at.desc()).limit(500).all()
    
    results = []
    for t in txs:
        member = db.query(models.Member).filter(models.Member.id == t.member_id).first()
        results.append({
            "id": str(t.id),
            "member_email": member.email if member else "Unknown",
            "member_name": member.full_name if member else "Unknown",
            "tx_type": t.tx_type,
            "amount": float(t.amount),
            "currency": t.currency or "USD",
            "description": t.description,
            "created_at": format_dt(t.created_at)
        })
    return results

@app.get("/api/admin/coin-airdrop-summary")
def get_coin_airdrop_summary(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Get total coins distributed for accounting / public offering journal."""
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    total_coins = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.tx_type == 'COIN_AIRDROP'
    ).scalar() or 0

    total_airdrop_count = db.query(models.Transaction).filter(
        models.Transaction.tx_type == 'COIN_AIRDROP'
    ).count()

    # Active (non-expired) broadcast events
    from datetime import datetime as _dt, timezone as _tz
    now = _dt.now(_tz.utc)
    active_events = db.query(models.AirdropEvent).filter(
        models.AirdropEvent.expires_at > now
    ).order_by(models.AirdropEvent.created_at.desc()).all()

    active_events_payload = [{
        "event_id": str(e.id),
        "amount_per_member": float(e.amount_per_member),
        "description": e.description,
        "created_at": e.created_at.isoformat() if e.created_at else None,
        "expires_at": e.expires_at.isoformat() if e.expires_at else None,
        "claim_count": db.query(models.AirdropClaim).filter(models.AirdropClaim.event_id == e.id).count()
    } for e in active_events]

    # Per-member breakdown
    member_coins = db.query(
        models.Member.email,
        models.Member.full_name,
        models.Member.telox_coins
    ).filter(models.Member.telox_coins > 0).order_by(models.Member.telox_coins.desc()).all()

    holders = [{
        "email": m.email,
        "name": m.full_name or "N/A",
        "coins": float(m.telox_coins)
    } for m in member_coins]

    return {
        "total_coins_distributed": float(total_coins),
        "total_airdrop_events": total_airdrop_count,
        "total_holders": len(holders),
        "holders": holders,
        "active_events": active_events_payload
    }

@app.get("/api/admin/reports")
def get_admin_reports(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    from datetime import datetime, timezone, timedelta
    from sqlalchemy import func
    
    pst_now = get_pst_now()
    today_start_pst = pst_now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_start_utc = today_start_pst.astimezone(timezone.utc)
    
    # 1. Weekly start (Monday of current week in PST)
    weekly_start_pst = today_start_pst - timedelta(days=today_start_pst.weekday())
    weekly_start_utc = weekly_start_pst.astimezone(timezone.utc)
    
    # 2. Monthly start (1st of current month in PST)
    monthly_start_pst = today_start_pst.replace(day=1)
    monthly_start_utc = monthly_start_pst.astimezone(timezone.utc)
    
    # 3. Quarterly start (Start of current quarter in PST)
    q_month = ((today_start_pst.month - 1) // 3) * 3 + 1
    quarterly_start_pst = today_start_pst.replace(month=q_month, day=1)
    quarterly_start_utc = quarterly_start_pst.astimezone(timezone.utc)
    
    # 4. YTD start (Jan 1 of current year in PST)
    ytd_start_pst = today_start_pst.replace(month=1, day=1)
    ytd_start_utc = ytd_start_pst.astimezone(timezone.utc)
    
    periods = {
        "daily": today_start_utc,
        "weekly": weekly_start_utc,
        "monthly": monthly_start_utc,
        "quarterly": quarterly_start_utc,
        "ytd": ytd_start_utc,
        "all_time": None
    }
    
    report_data = {}
    for label, start_date in periods.items():
        # Sales query (completed orders total amount)
        sales_q = db.query(func.sum(models.Order.total_amount)).filter(models.Order.status == 'COMPLETED')
        if start_date:
            sales_q = sales_q.filter(models.Order.created_at >= start_date)
        sales_val = sales_q.scalar() or Decimal('0.00')
        
        # Payouts query (PAID payout requests)
        payouts_q = db.query(func.sum(models.PayoutRequest.amount)).filter(models.PayoutRequest.status == 'PAID')
        if start_date:
            payouts_q = payouts_q.filter(
                func.coalesce(models.PayoutRequest.processed_at, models.PayoutRequest.requested_at) >= start_date
            )
        payouts_val = payouts_q.scalar() or Decimal('0.00')
        
        # Payouts count
        payouts_cnt_q = db.query(models.PayoutRequest).filter(models.PayoutRequest.status == 'PAID')
        if start_date:
            payouts_cnt_q = payouts_cnt_q.filter(
                func.coalesce(models.PayoutRequest.processed_at, models.PayoutRequest.requested_at) >= start_date
            )
        payouts_cnt = payouts_cnt_q.count()
        
        # Distributed payouts (DAILY_DIVIDEND, COMMISSION, RANK_BONUS, CENTER_BONUS, BRANCH_BONUS, DAILY_DIVIDEND_REVERSAL)
        dist_q = db.query(func.sum(models.Transaction.amount)).filter(
            models.Transaction.tx_type.in_(['DAILY_DIVIDEND', 'COMMISSION', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS', 'DAILY_DIVIDEND_REVERSAL'])
        )
        if start_date:
            dist_q = dist_q.filter(models.Transaction.created_at >= start_date)
        dist_val = dist_q.scalar() or Decimal('0.00')
        
        # COGS = 20% of sales
        cogs = sales_val * Decimal('0.20')
        # Basic Profit = 5% of sales
        basic_profit = sales_val * Decimal('0.05')
        # Distributed payouts
        distributed = dist_val
        # Remaining 75% of sales is allocated for distributions. Any undistributed part goes to TeloX / Company.
        telox_allocation = max(Decimal('0.00'), sales_val * Decimal('0.75') - distributed)
        
        # Payout Admin Fee = 5% of gross payout requests (since net paid is 92%)
        payout_fees = (payouts_val / Decimal('0.92')) * Decimal('0.05')
        # Agent Operational Fee = 3% of gross payout requests
        agent_op_fees = (payouts_val / Decimal('0.92')) * Decimal('0.03')
        
        # USDT Withdrawal Fee Stats (Completed Withdrawals)
        usdt_fees_q = db.query(func.sum(models.UsdtTransaction.fee)).filter(
            models.UsdtTransaction.tx_type == 'withdrawal',
            models.UsdtTransaction.status == 'completed'
        )
        if start_date:
            usdt_fees_q = usdt_fees_q.filter(models.UsdtTransaction.created_at >= start_date)
        usdt_fees_val = usdt_fees_q.scalar() or Decimal('0.00')
        
        # 1/3 is estimated TRX gas cost paid by company, 2/3 is TeloX net income
        estimated_trx_cost = (usdt_fees_val / Decimal('3.00')).quantize(Decimal('0.01'))
        telox_usdt_net_income = usdt_fees_val - estimated_trx_cost
        
        # Net Company Intake = basic_profit + telox_allocation + payout_fees + agent_op_fees + telox_usdt_net_income
        net_company_intake = basic_profit + telox_allocation + payout_fees + agent_op_fees + telox_usdt_net_income
        
        report_data[label] = {
            "sales": float(sales_val),
            "cogs": float(cogs),
            "basic_profit": float(basic_profit),
            "distributed": float(distributed),
            "telox_allocation": float(telox_allocation),
            "payouts": float(payouts_val),
            "payout_fees": float(payout_fees),
            "agent_op_fees": float(agent_op_fees),
            "payouts_count": payouts_cnt,
            "usdt_withdrawal_fees": float(usdt_fees_val),
            "estimated_trx_gas_cost": float(estimated_trx_cost),
            "telox_usdt_net_income": float(telox_usdt_net_income),
            "net_company_intake": float(net_company_intake)
        }
        
    # Total Member's Wallet Balance (except TeloX branch head usazeus1@gmail.com)
    total_member_wallet_balance = db.query(func.sum(models.Member.cash_wallet)).filter(
        models.Member.email != 'usazeus1@gmail.com'
    ).scalar() or Decimal('0.00')
    
    report_data["total_member_wallet_balance"] = float(total_member_wallet_balance)
    
    return report_data

@app.get("/api/admin/stats/full")
def get_admin_stats_full(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    total_users = db.query(models.Member).count()
    total_orders = db.query(models.Order).count()
    total_sales = db.query(func.sum(models.Order.total_amount)).filter(models.Order.status == 'COMPLETED').scalar() or 0
    total_payouts = db.query(func.sum(models.PayoutRequest.amount)).filter(models.PayoutRequest.status == 'PAID').scalar() or 0
    pending_payouts = db.query(models.PayoutRequest).filter(models.PayoutRequest.status == 'PENDING').count()
    total_coins = db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.tx_type == 'COIN_AIRDROP').scalar() or 0
    total_commissions = db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.tx_type == 'COMMISSION').scalar() or 0
    total_daily_dividends = db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.tx_type == 'DAILY_DIVIDEND').scalar() or 0
    total_rank_bonuses = db.query(func.sum(models.Transaction.amount)).filter(models.Transaction.tx_type == 'RANK_BONUS').scalar() or 0
    
    # Today's dividend stats (use proper PST-to-UTC range)
    from datetime import timedelta as _td
    pst_now = get_pst_now()
    _today_start_pst = pst_now.replace(hour=0, minute=0, second=0, microsecond=0)
    _today_start_utc = _today_start_pst.astimezone(timezone.utc)
    _today_end_utc = (_today_start_pst + _td(days=1)).astimezone(timezone.utc)
    today_total_dividend = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.tx_type.in_(['COMMISSION', 'DAILY_DIVIDEND', 'RANK_BONUS', 'CENTER_BONUS', 'BRANCH_BONUS']),
        models.Transaction.created_at >= _today_start_utc,
        models.Transaction.created_at < _today_end_utc
    ).scalar() or 0
    today_daily_dividend = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.tx_type == 'DAILY_DIVIDEND',
        models.Transaction.created_at >= _today_start_utc,
        models.Transaction.created_at < _today_end_utc
    ).scalar() or 0
    today_commission = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.tx_type == 'COMMISSION',
        models.Transaction.created_at >= _today_start_utc,
        models.Transaction.created_at < _today_end_utc
    ).scalar() or 0
    today_rank_bonus = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.tx_type == 'RANK_BONUS',
        models.Transaction.created_at >= _today_start_utc,
        models.Transaction.created_at < _today_end_utc
    ).scalar() or 0

    return {
        "total_users": total_users,
        "total_orders": total_orders,
        "total_sales": float(total_sales),
        "total_payouts": float(total_payouts),
        "pending_payouts_count": pending_payouts,
        "total_coins_distributed": float(total_coins),
        "total_commissions": float(total_commissions),
        "total_daily_dividends": float(total_daily_dividends),
        "total_rank_bonuses": float(total_rank_bonuses),
        "today_total_dividend": float(today_total_dividend),
        "today_daily_dividend": float(today_daily_dividend),
        "today_commission": float(today_commission),
        "today_rank_bonus": float(today_rank_bonus)
    }

@app.get("/api/admin/sales/daily")
def get_daily_sales_stats(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    orders = db.query(models.Order.total_amount, models.Order.created_at).filter(
        models.Order.status == 'COMPLETED'
    ).order_by(models.Order.created_at.asc()).all()
    
    pst_tz = pytz.timezone('US/Pacific')
    daily_sales = {}
    for amount, created_at in orders:
        if not created_at: continue
        pst_dt = created_at.replace(tzinfo=timezone.utc).astimezone(pst_tz)
        date_str = pst_dt.strftime('%Y-%m-%d')
        daily_sales[date_str] = daily_sales.get(date_str, 0.0) + float(amount)
        
    sorted_dates = sorted(daily_sales.keys())
    if not sorted_dates:
        return []
        
    first_date = datetime.strptime(sorted_dates[0], '%Y-%m-%d').date()
    today_date = get_pst_now().date()
    
    from datetime import timedelta
    cur_date = first_date
    ts_data = []
    running_total = 0.0
    
    while cur_date <= today_date:
        d_str = cur_date.strftime('%Y-%m-%d')
        sales = daily_sales.get(d_str, 0.0)
        running_total += sales
        ts_data.append({
            "date": d_str,
            "daily_sales": sales,
            "cumulative_sales": running_total
        })
        cur_date += timedelta(days=1)
        
    for i in range(len(ts_data)):
        start_idx = max(0, i - 6)
        window = ts_data[start_idx:i+1]
        moving_avg = sum(x["daily_sales"] for x in window) / len(window)
        ts_data[i]["moving_average"] = round(moving_avg, 2)
        ts_data[i]["cumulative_sales"] = round(ts_data[i]["cumulative_sales"], 2)
        ts_data[i]["daily_sales"] = round(ts_data[i]["daily_sales"], 2)
        
    return ts_data

from pydantic import BaseModel

class AdminAirdropRequest(BaseModel):
    email: str = ""
    amount: float
    description: str = ""
    target: str = "single"  # "single" or "all"
    conductor_email: str = ""  # required when target == "all"


class AirdropClaimRequest(BaseModel):
    auth_code: str = ""

@app.post("/api/admin/coin-airdrop")
def admin_coin_airdrop(req: AdminAirdropRequest, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")

    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")

    if req.target == "all":
        # Conductor-based event: admin picks a conductor, an auth code is sent to
        # the conductor via system message, and members must enter the code to claim.
        if not req.conductor_email or not req.conductor_email.strip():
            raise HTTPException(status_code=400, detail="Conductor email is required for All Members airdrop")

        conductor = db.query(models.Member).filter(
            models.Member.email == req.conductor_email.strip()
        ).first()
        if not conductor:
            raise HTTPException(status_code=404, detail="Conductor member not found")

        from datetime import timedelta as _td
        expires_at = datetime.now(timezone.utc) + _td(minutes=10)
        description = req.description or "TeloX Coin Airdrop Event"

        _code_chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        auth_code = "".join(secrets.choice(_code_chars) for _ in range(6))

        event = models.AirdropEvent(
            amount_per_member=req.amount,
            description=description,
            created_by_admin_id=current_user.id,
            conductor_id=conductor.id,
            auth_code=auth_code,
            expires_at=expires_at
        )
        db.add(event)
        db.flush()  # Get event.id

        db.add(models.AdminLog(
            admin_id=current_user.id,
            target_type='AIRDROP_EVENT',
            target_id=str(event.id),
            action='COIN_AIRDROP_BROADCAST',
            new_value=f"Conductor airdrop event: {req.amount} coins per member, conductor {conductor.email}, auth code {auth_code}, expires at {expires_at.isoformat()}. Memo: {description}"
        ))

        db.add(models.Notification(
            member_id=conductor.id,
            title="TeloX Coin Airdrop Auth Code",
            content=f"You are the conductor for the TeloX Coin Airdrop event ({description}). Auth code: {auth_code}. Please notify qualified members off-line; they must enter this code to claim {req.amount} coins within 10 minutes."
        ))

        db.commit()
        return {
            "message": "Success",
            "event_id": str(event.id),
            "expires_at": expires_at.isoformat(),
            "amount_per_member": float(req.amount),
            "description": description,
            "auth_code": auth_code,
            "conductor_email": conductor.email
        }

    # Locate single recipient
    recipient = db.query(models.Member).filter(models.Member.email == req.email).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient not found")

    old_coins = float(recipient.telox_coins or 0)
    new_coins = old_coins + req.amount

    # Update recipient balance
    recipient.telox_coins = new_coins

    # Create Transaction record
    tx = models.Transaction(
        member_id=recipient.id,
        tx_type="COIN_AIRDROP",
        amount=float(req.amount),
        currency="COIN",
        description=req.description or "Manual Admin Incentive Airdrop"
    )
    db.add(tx)

    # Create Audit Log
    db.add(models.AdminLog(
        admin_id=current_user.id,
        target_type='MEMBER',
        target_id=str(recipient.id),
        action='COIN_AIRDROP',
        new_value=f"Airdropped {req.amount} TeloX Coins to {recipient.email}. New Balance: {new_coins}. Memo: {req.description}"
    ))

    db.commit()
    return {"message": "Success", "new_balance": new_coins}

@app.get("/api/airdrop/pending")
def get_pending_airdrop_events(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Return all active (non-expired) airdrop events the current member has not yet claimed."""
    now = datetime.now(timezone.utc)

    # Subquery: events already claimed by this member
    claimed_subq = db.query(models.AirdropClaim.event_id).filter(
        models.AirdropClaim.member_id == current_user.id
    ).subquery()

    events = db.query(models.AirdropEvent).filter(
        models.AirdropEvent.expires_at > now,
        ~models.AirdropEvent.id.in_(claimed_subq)
    ).order_by(models.AirdropEvent.created_at.desc()).all()

    return [{
        "event_id": str(e.id),
        "amount_per_member": float(e.amount_per_member),
        "description": e.description,
        "created_at": e.created_at.isoformat() if e.created_at else None,
        "expires_at": e.expires_at.isoformat() if e.expires_at else None,
        "seconds_remaining": max(0, int((e.expires_at - now).total_seconds())),
        "requires_code": bool(e.auth_code)
    } for e in events]


@app.post("/api/airdrop/claim/{event_id}")
def claim_airdrop_event(event_id: str, req: AirdropClaimRequest = AirdropClaimRequest(), db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Claim a pending airdrop event for the current member. Idempotent; expires after 10 min.
    Code-gated events require the auth code issued to the conductor."""
    try:
        ev_uuid = UUID(event_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid event id")

    event = db.query(models.AirdropEvent).filter(models.AirdropEvent.id == ev_uuid).first()
    if not event:
        raise HTTPException(status_code=404, detail="Airdrop event not found")

    if event.auth_code:
        if not req.auth_code or req.auth_code.strip().upper() != event.auth_code:
            raise HTTPException(status_code=403, detail="Invalid auth code")

    now = datetime.now(timezone.utc)
    if event.expires_at <= now:
        raise HTTPException(status_code=410, detail="Airdrop event has expired")

    # Idempotency: already claimed?
    existing = db.query(models.AirdropClaim).filter(
        models.AirdropClaim.event_id == event.id,
        models.AirdropClaim.member_id == current_user.id
    ).first()
    if existing:
        return {
            "message": "Already claimed",
            "new_balance": float(current_user.telox_coins or 0),
            "amount": float(existing.amount_snapshot or event.amount_per_member)
        }

    amount = Decimal(str(event.amount_per_member))

    # Credit member's coin balance
    current_user.telox_coins = (current_user.telox_coins or Decimal("0")) + amount
    new_balance = float(current_user.telox_coins)

    # Create transaction record
    tx = models.Transaction(
        member_id=current_user.id,
        tx_type="COIN_AIRDROP",
        amount=amount,
        currency="COIN",
        description=f"TeloX Coin Airdrop Event: {event.description or 'Airdrop'} (Event {str(event.id)[:8]})"
    )
    db.add(tx)
    db.flush()

    # Record claim
    claim = models.AirdropClaim(
        event_id=event.id,
        member_id=current_user.id,
        transaction_id=tx.id,
        amount_snapshot=event.amount_per_member
    )
    db.add(claim)
    db.commit()

    return {
        "message": "Success",
        "amount": amount,
        "new_balance": new_balance
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

# ============================================================
# EMAIL SYSTEM ENDPOINTS
# ============================================================

# ---- Email Request (Member applies for @teloxlife.com address) ----

@app.post("/api/email/request", response_model=schemas.EmailRequestResponse)
def request_email_address(req: schemas.EmailRequestCreate, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Member requests a @teloxlife.com email address."""
    # Validate format
    requested = req.requested_address.strip().lower()
    if not requested or not requested.isalnum():
        raise HTTPException(status_code=400, detail="Address must be alphanumeric")
    
    # Check if already requested by this member
    existing = db.query(models.EmailRequest).filter(
        models.EmailRequest.member_id == current_user.id,
        models.EmailRequest.status == "PENDING"
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="You already have a pending request")
    
    # Check if member already has an account
    has_account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if has_account:
        raise HTTPException(status_code=400, detail="You already have an email account")
    
    # Check if address is already taken
    full_email = f"{requested}@teloxlife.com"
    taken = db.query(models.EmailAccount).filter(
        models.EmailAccount.email_address == full_email
    ).first()
    if taken:
        raise HTTPException(status_code=400, detail="This email address is already taken")
    
    # Check email_verifications for pending
    pending_verify = db.query(models.EmailVerification).filter(
        models.EmailVerification.email == full_email,
        models.EmailVerification.purpose == "EMAIL_REGISTER",
        models.EmailVerification.is_used == False
    ).first()
    if pending_verify and pending_verify.expires_at > datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Verification pending for this address")
    
    # Create request
    email_request = models.EmailRequest(
        member_id=current_user.id,
        requested_address=requested,
        reason=req.reason
    )
    db.add(email_request)
    db.commit()
    db.refresh(email_request)
    
    # Notify admins
    admins = db.query(models.Member).filter(models.Member.is_admin == True).all()
    for admin in admins:
        db.add(models.Notification(
            member_id=admin.id,
            title="New Email Request",
            content=f"Member {current_user.full_name or current_user.email} (ID: {current_user.telox_id}) requested {full_email}"
        ))
    db.commit()
    
    return email_request


@app.get("/api/email/requests/me", response_model=List[schemas.EmailRequestResponse])
def get_my_email_requests(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Get current member's email requests."""
    return db.query(models.EmailRequest).filter(
        models.EmailRequest.member_id == current_user.id
    ).order_by(models.EmailRequest.created_at.desc()).all()

# ---- Admin: Manage Email Requests ----

@app.get("/api/admin/email/requests", response_model=List[schemas.EmailRequestResponse])
def admin_list_email_requests(status: Optional[str] = None, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Admin: list all email requests."""
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")
    query = db.query(models.EmailRequest).order_by(models.EmailRequest.created_at.desc())
    if status:
        query = query.filter(models.EmailRequest.status == status)
    rows = query.all()
    out = []
    for r in rows:
        m = r.member
        out.append({
            "id": r.id,
            "member_id": r.member_id,
            "requested_address": r.requested_address,
            "status": r.status,
            "reason": r.reason,
            "admin_notes": r.admin_notes,
            "created_at": r.created_at,
            "reviewed_at": r.reviewed_at,
            "reviewed_by": r.reviewed_by,
            "member_name": m.full_name if m else None,
            "member_telox_id": m.telox_id if m else None,
            "member_email": m.email if m else None,
        })
    return out

@app.get("/api/admin/email/accounts", response_model=List[schemas.EmailAccountResponse])
def admin_list_email_accounts(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Admin: list all email accounts."""
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")
    rows = db.query(models.EmailAccount).order_by(models.EmailAccount.created_at.desc()).all()
    out = []
    for a in rows:
        m = a.member
        out.append({
            "id": a.id,
            "member_id": a.member_id,
            "email_address": a.email_address,
            "status": a.status,
            "quota_mb": a.quota_mb,
            "used_mb": a.used_mb,
            "created_at": a.created_at,
            "approved_at": a.approved_at,
            "approved_by": a.approved_by,
            "member_name": m.full_name if m else None,
            "member_telox_id": m.telox_id if m else None,
            "member_email": m.email if m else None,
        })
    return out

@app.patch("/api/admin/email/accounts/{account_id}", response_model=schemas.EmailAccountResponse)
def admin_update_email_account(account_id: UUID, req: schemas.EmailAccountUpdate, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Admin: update email account status or quota."""
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")
    account = db.query(models.EmailAccount).filter(models.EmailAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if req.status is not None:
        account.status = req.status
    if req.quota_mb is not None:
        account.quota_mb = req.quota_mb
    db.commit()
    db.refresh(account)
    return account


@app.patch("/api/admin/email/requests/{request_id}", response_model=schemas.EmailRequestResponse)
def admin_review_email_request(request_id: UUID, req: schemas.EmailRequestReview, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Admin: approve or reject email request."""
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Admin only")
    
    email_request = db.query(models.EmailRequest).filter(
        models.EmailRequest.id == request_id
    ).with_for_update().first()
    if not email_request:
        raise HTTPException(status_code=404, detail="Request not found")
    if email_request.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Request already {email_request.status.lower()}")
    
    email_request.status = req.status
    email_request.admin_notes = req.admin_notes
    email_request.reviewed_at = datetime.now(timezone.utc)
    email_request.reviewed_by = current_user.id
    
    try:
        if req.status == "APPROVED":
            existing_account = db.query(models.EmailAccount).filter(
                models.EmailAccount.member_id == email_request.member_id
            ).first()
            if existing_account:
                raise HTTPException(status_code=409, detail=f"Member already has an email account: {existing_account.email_address}")
            
            # Create email account
            full_email = f"{email_request.requested_address}@teloxlife.com"
            password = secrets.token_urlsafe(16)
            password_hash = auth.get_password_hash(password)
            
            email_account = models.EmailAccount(
                member_id=email_request.member_id,
                email_address=full_email,
                password_hash=password_hash,
                status="ACTIVE",
                approved_at=datetime.now(timezone.utc),
                approved_by=current_user.id
            )
            db.add(email_account)
            
            # Replace member's primary login email with the new @teloxlife.com address
            original_email = email_request.member.email
            email_request.member.email = full_email
            
            # Notify member with credentials
            db.add(models.Notification(
                member_id=email_request.member_id,
                title="Email Request Approved!",
                content=f"Your @teloxlife.com email has been created: {full_email}\nTemporary password: {password}\nPlease log in to webmail and change your password immediately."
            ))
            
            # Send email with credentials to the original address so they can access the new account
            from email_utils import send_email
            send_email(
                original_email,
                "Your TeloxLife Email Account Created",
                f"Your @teloxlife.com email has been approved and created!\n\nEmail: {full_email}\nTemporary password: {password}\n\nLog in at https://mail.teloxlife.com and change your password immediately.",
                "info@teloxlife.com",
                content_type="plain"
            )
            
            # Notify all admins about the activation
            admins = db.query(models.Member).filter(models.Member.is_admin == True).all()
            for admin in admins:
                db.add(models.Notification(
                    member_id=admin.id,
                    title="Email Request Approved",
                    content=f"Email activated: {full_email} for {email_request.member.full_name or original_email} (ID: {email_request.member.telox_id})."
                ))
        
        else:
            # Notify member of rejection
            db.add(models.Notification(
                member_id=email_request.member_id,
                title="Email Request Update",
                content=f"Your request for {email_request.requested_address}@teloxlife.com was {req.status.lower()}."
            ))
            
            # Notify all admins about the rejection
            admins = db.query(models.Member).filter(models.Member.is_admin == True).all()
            for admin in admins:
                db.add(models.Notification(
                    member_id=admin.id,
                    title="Email Request Rejected",
                    content=f"Email request for {email_request.requested_address}@teloxlife.com was rejected by {current_user.full_name or current_user.email}."
                ))
        
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Member already has an email account")
    db.refresh(email_request)
    return email_request

# ---- Member: Email Account Management ----

@app.get("/api/email/account", response_model=schemas.EmailAccountResponse)
def get_my_email_account(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Get current member's email account."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account found. Request one first.")
    return account


@app.post("/api/email/account/change-password")
def change_email_password(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Change email password (for Dovecot IMAP auth)."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    if account.status != "ACTIVE":
        raise HTTPException(status_code=403, detail="Account not active")
    
    current_password = req.get("current_password", "")
    new_password = req.get("new_password", "")
    if not current_password or not new_password:
        raise HTTPException(status_code=400, detail="Both passwords required")
    
    if not auth.verify_password(current_password, account.password_hash):
        raise HTTPException(status_code=401, detail="Current password incorrect")
    
    account.password_hash = auth.get_password_hash(new_password)
    db.commit()
    return {"message": "Password changed successfully"}


# ---- Webmail: IMAP-like API ----

@app.get("/api/webmail/folders")
def get_folders(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    """Get mailbox folders with message counts."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    
    folders = ["INBOX", "SENT", "DRAFTS", "TRASH", "JUNK"]
    result = []
    for folder in folders:
        total = db.query(models.EmailMessage).filter(
            models.EmailMessage.account_id == account.id,
            models.EmailMessage.folder == folder
        ).count()
        unread = db.query(models.EmailMessage).filter(
            models.EmailMessage.account_id == account.id,
            models.EmailMessage.folder == folder,
            models.EmailMessage.is_read == False
        ).count()
        result.append({
            "name": folder,
            "total": total,
            "unread": unread
        })
    return result


@app.get("/api/webmail/messages", response_model=schemas.WebmailSyncResponse)
def get_messages(
    folder: str = "INBOX",
    page: int = 1,
    page_size: int = 50,
    search: Optional[str] = None,
    db: Session = Depends(database.get_db),
    current_user: models.Member = Depends(get_current_member)
):
    """Get messages in a folder with pagination."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    
    query = db.query(models.EmailMessage).filter(
        models.EmailMessage.account_id == account.id,
        models.EmailMessage.folder == folder.upper()
    )
    
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            models.EmailMessage.subject.ilike(search_term) |
            models.EmailMessage.from_address.ilike(search_term) |
            models.EmailMessage.body_text.ilike(search_term)
        )
    
    total = query.count()
    unread_count = query.filter(models.EmailMessage.is_read == False).count()
    
    messages = query.order_by(
        models.EmailMessage.received_at.desc()
    ).offset((page - 1) * page_size).limit(page_size).all()
    
    return {
        "messages": messages,
        "total": total,
        "unread_count": unread_count,
        "folder": folder,
        "page": page,
        "page_size": page_size
    }

@app.get("/api/webmail/messages/{message_id}", response_model=schemas.EmailMessageResponse)
def get_message(
    message_id: UUID,
    db: Session = Depends(database.get_db),
    current_user: models.Member = Depends(get_current_member)
):
    """Get single message with full content."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    
    message = db.query(models.EmailMessage).filter(
        models.EmailMessage.id == message_id,
        models.EmailMessage.account_id == account.id
    ).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return message


@app.patch("/api/webmail/messages/{message_id}/read")
def mark_read(
    message_id: UUID,
    req: schemas.EmailReadUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.Member = Depends(get_current_member)
):
    """Mark message as read/unread."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    
    message = db.query(models.EmailMessage).filter(
        models.EmailMessage.id == message_id,
        models.EmailMessage.account_id == account.id
    ).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    message.is_read = req.is_read
    db.commit()
    return {"message": "Updated"}


@app.patch("/api/webmail/messages/{message_id}/flag")
def toggle_flag(
    message_id: UUID,
    req: schemas.EmailFlagUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.Member = Depends(get_current_member)
):
    """Toggle message flag."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    
    message = db.query(models.EmailMessage).filter(
        models.EmailMessage.id == message_id,
        models.EmailMessage.account_id == account.id
    ).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    message.is_flagged = req.is_flagged
    db.commit()
    return {"message": "Updated"}


@app.patch("/api/webmail/messages/{message_id}/move")
def move_message(
    message_id: UUID,
    req: schemas.EmailFolderUpdate,
    db: Session = Depends(database.get_db),
    current_user: models.Member = Depends(get_current_member)
):
    """Move message to different folder."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    
    message = db.query(models.EmailMessage).filter(
        models.EmailMessage.id == message_id,
        models.EmailMessage.account_id == account.id
    ).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    valid_folders = ["INBOX", "SENT", "DRAFTS", "TRASH", "JUNK"]
    if req.folder.upper() not in valid_folders:
        raise HTTPException(status_code=400, detail="Invalid folder")
    
    message.folder = req.folder.upper()
    if req.folder.upper() == "TRASH":
        message.is_deleted = True
    db.commit()
    return {"message": "Moved"}


@app.delete("/api/webmail/messages/{message_id}")
def delete_message(
    message_id: UUID,
    permanent: bool = False,
    db: Session = Depends(database.get_db),
    current_user: models.Member = Depends(get_current_member)
):
    """Delete message (soft delete to TRASH, or permanent)."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    
    message = db.query(models.EmailMessage).filter(
        models.EmailMessage.id == message_id,
        models.EmailMessage.account_id == account.id
    ).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    if permanent:
        db.delete(message)
    else:
        message.folder = "TRASH"
        message.is_deleted = True
    db.commit()
    return {"message": "Deleted"}


@app.post("/api/webmail/send", response_model=schemas.EmailMessageResponse)
def send_email_webmail(
    req: schemas.EmailMessageCreate,
    db: Session = Depends(database.get_db),
    current_user: models.Member = Depends(get_current_member)
):
    """Send email from webmail (stores in SENT folder, queues via Mail API)."""
    account = db.query(models.EmailAccount).filter(
        models.EmailAccount.member_id == current_user.id
    ).first()
    if not account:
        raise HTTPException(status_code=404, detail="No email account")
    if account.status != "ACTIVE":
        raise HTTPException(status_code=403, detail="Account not active")
    
    import json
    import uuid as uuid_lib
    
    # Store in SENT folder first
    message_id = f"<{uuid_lib.uuid4()}@teloxlife.com>"
    sent_msg = models.EmailMessage(
        account_id=account.id,
        message_id=message_id,
        folder="SENT",
        subject=req.subject,
        from_address=account.email_address,
        to_addresses=json.dumps([str(e) for e in req.to]),
        cc_addresses=json.dumps([str(e) for e in req.cc]) if req.cc else None,
        body_text=req.body_text,
        body_html=req.body_html,
        is_read=True,
        sent_at=datetime.now(timezone.utc),
        size_bytes=len(req.body_text or "") + len(req.body_html or "")
    )
    db.add(sent_msg)
    db.commit()
    db.refresh(sent_msg)
    
    # Queue via SendGrid
    from email_utils import send_email
    all_recipients = list(req.to)
    if req.cc:
        all_recipients.extend([str(c) for c in req.cc])
    for recipient in all_recipients:
        send_email(
            to_email=str(recipient),
            subject=req.subject,
            body=req.body_html or req.body_text or "",
            sender=account.email_address
        )
    
    return sent_msg

# ---- Inbound Email Processing (called by Postfix/Dovecot pipe) ----

@app.post("/api/email/inbound")
def receive_inbound_email(
    sender: str = Body(...),
    recipients: str = Body(...),  # JSON array
    subject: str = Body(...),
    body_text: str = Body(...),
    body_html: str = Body(...),
    message_id: str = Body(...),
    request: Request = None,
    db: Session = Depends(database.get_db)
):
    """Receive inbound email from Postfix pipe. Creates EmailMessage for each recipient."""
    # SECURITY: only the mail server (inbound-sync.py, which authenticates with
    # X-Internal-Key) may inject inbound email. Without this anyone could forge
    # in-app emails/notifications to members (phishing vector).
    key = (request.headers.get("X-Internal-Key") or "") if request else ""
    expected = os.getenv("WALLET_API_KEY", "")
    if not expected or key != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")
    import json
    
    recipient_list = json.loads(recipients)
    results = []
    
    for rcpt in recipient_list:
        # Find matching email account
        account = db.query(models.EmailAccount).filter(
            models.EmailAccount.email_address == rcpt,
            models.EmailAccount.status == "ACTIVE"
        ).first()
        
        if not account:
            results.append({"recipient": rcpt, "status": "no_account"})
            continue
        
        # Check quota
        if account.used_mb >= account.quota_mb:
            results.append({"recipient": rcpt, "status": "quota_exceeded"})
            continue
        
        # Create message
        msg = models.EmailMessage(
            account_id=account.id,
            message_id=message_id,
            folder="INBOX",
            subject=subject,
            from_address=sender,
            to_addresses=recipients,
            body_text=body_text,
            body_html=body_html,
            size_bytes=len(body_text) + len(body_html)
        )
        db.add(msg)
        
        # Update quota usage
        account.used_mb += 1  # approximate
        
        # Create notification
        db.add(models.Notification(
            member_id=account.member_id,
            title=f"New Email: {subject}",
            content=f"From: {sender}"
        ))
        
        results.append({"recipient": rcpt, "status": "delivered", "message_id": message_id})
    
    db.commit()
    return {"results": results}

# ---- Contact Form ----

@app.post("/api/contact")
def submit_contact_form(
    name: str = Body(...),
    email: str = Body(...),
    subject: str = Body(...),
    message: str = Body(...)
):
    """Receive contact form submission and forward to info@teloxlife.com."""
    from email_utils import send_email

    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6;">
        <h2 style="color: #D4AF37;">New Contact Form Submission</h2>
        <p><strong>Name:</strong> {name}</p>
        <p><strong>Email:</strong> {email}</p>
        <p><strong>Subject:</strong> {subject}</p>
        <hr style="border: 1px solid #eee;">
        <p><strong>Message:</strong></p>
        <p>{message.replace(chr(10), '<br>')}</p>
        <hr style="border: 1px solid #eee;">
        <p style="color: #888; font-size: 0.85rem;">Sent from TeloxLife Contact Form</p>
    </body>
    </html>
    """

    plain_body = f"New Contact Form Submission\n\nName: {name}\nEmail: {email}\nSubject: {subject}\n\nMessage:\n{message}\n\n---\nSent from TeloxLife Contact Form"

    sent = send_email(
        to_email="info@teloxlife.com",
        subject=f"[Contact] {subject}",
        body=html_body,
        sender="info@teloxlife.com"
    )

    if sent:
        return {"status": "success", "message": "Your message has been sent."}
    else:
        raise HTTPException(status_code=500, detail="Failed to send message. Please try again later.")


# ── Supply Chain Allocation System ──

PACIFIC_TZ = pytz.timezone("America/Los_Angeles")
SUPPLY_CHAIN_START = PACIFIC_TZ.localize(datetime(2026, 8, 1, 0, 0, 0))
TEMP_CODE_MINUTES = 15


def _random_temp_code(length=6):
    import secrets
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _secure_link(supplier: models.SupplyChainSupplier) -> str:
    return f"/static/supply_chains.html?s={supplier.id}&k={supplier.access_key or ''}"


def _supplier_status(db: Session, supplier: models.SupplyChainSupplier):
    now_pacific = datetime.now(PACIFIC_TZ)
    pct = float(supplier.allocation_pct or 25.00)
    configured = {p.product_id for p in supplier.products}
    if now_pacific < SUPPLY_CHAIN_START or not configured:
        return {
            "active": now_pacific >= SUPPLY_CHAIN_START,
            "message": "Supply chain allocation starts August 1, 2026 (Pacific Time)" if now_pacific < SUPPLY_CHAIN_START else None,
            "supplier": supplier.company_name or supplier.username,
            "allocation_pct": pct,
            "products": [],
            "total_sales": 0.00,
            "allocation_amount": 0.00,
            "period_start": SUPPLY_CHAIN_START.isoformat(),
            "period_end": now_pacific.isoformat()
        }
    rows = db.query(
        models.Product.id,
        models.Product.name_en,
        models.Product.name_ko,
        func.coalesce(func.sum(models.OrderItem.subtotal), 0),
        func.coalesce(func.sum(models.OrderItem.quantity), 0)
    ).join(models.OrderItem, models.OrderItem.product_id == models.Product.id) \
     .join(models.Order, models.Order.id == models.OrderItem.order_id) \
     .filter(
         models.Order.created_at >= SUPPLY_CHAIN_START,
         models.Order.status.in_(["COMPLETED", "PAID"])
     ).group_by(models.Product.id, models.Product.name_en, models.Product.name_ko) \
     .order_by(models.Product.id).all()
    product_sales = []
    total_sales = 0.0
    for pid, name_en, name_ko, sales, qty in rows:
        if pid not in configured:
            continue
        s = float(sales)
        total_sales += s
        product_sales.append({
            "product_id": pid,
            "name_en": name_en,
            "name_ko": name_ko,
            "sales": round(s, 2),
            "qty": int(qty)
        })
    total_sales = round(total_sales, 2)
    return {
        "active": True,
        "supplier": supplier.company_name or supplier.username,
        "allocation_pct": pct,
        "products": product_sales,
        "total_sales": total_sales,
        "allocation_amount": round(total_sales * pct / 100, 2),
        "period_start": SUPPLY_CHAIN_START.isoformat(),
        "period_end": now_pacific.isoformat()
    }


@app.post("/api/supply-chain/access")
def supply_chain_access(req: dict, db: Session = Depends(database.get_db)):
    """Validate the supplier's secure link (s + k) and one-time temporary auth code."""
    supplier_id = str(req.get("supplier_id", "")).strip()
    access_key = str(req.get("access_key", "")).strip()
    code = str(req.get("code", "")).strip().upper()
    supplier = db.query(models.SupplyChainSupplier).filter(models.SupplyChainSupplier.id == supplier_id).first()
    if (not supplier or not supplier.access_key or supplier.access_key != access_key
            or not supplier.is_active):
        raise HTTPException(status_code=401, detail="Invalid access link")
    now = datetime.now(timezone.utc)
    if (not supplier.temp_code or supplier.temp_code != code
            or not supplier.temp_code_expires or now > supplier.temp_code_expires):
        raise HTTPException(status_code=401, detail="Invalid or expired authentication code. Please contact your admin for a new code.")
    token = auth.create_access_token(
        data={"sub": supplier.username, "supplier_id": str(supplier.id), "type": "supplier"},
        expires_delta=timedelta(minutes=TEMP_CODE_MINUTES)
    )
    return {"token": token, "status": _supplier_status(db, supplier)}


def get_current_supplier(token: str = Depends(OAuth2PasswordBearer(tokenUrl="/api/supply-chain/access")), db: Session = Depends(database.get_db)):
    from jose import JWTError, jwt
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        if payload.get("type") != "supplier":
            raise HTTPException(status_code=401, detail="Invalid token type")
        supplier_id = payload.get("supplier_id")
        username = payload.get("sub")
        supplier = db.query(models.SupplyChainSupplier).filter(
            models.SupplyChainSupplier.id == supplier_id,
            models.SupplyChainSupplier.username == username,
            models.SupplyChainSupplier.is_active == True
        ).first()
        if not supplier:
            raise HTTPException(status_code=401, detail="Supplier not found")
        return supplier
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


@app.get("/api/supply-chain/status")
def supply_chain_status(current_supplier: models.SupplyChainSupplier = Depends(get_current_supplier), db: Session = Depends(database.get_db)):
    return _supplier_status(db, current_supplier)


def _apply_supplier_products(db: Session, supplier: models.SupplyChainSupplier, product_ids):
    supplier.products = []
    for pid in (product_ids or []):
        supplier.products.append(models.SupplyChainSupplierProduct(supplier_id=supplier.id, product_id=int(pid)))


@app.get("/api/admin/suppliers")
def admin_get_suppliers(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    suppliers = db.query(models.SupplyChainSupplier).order_by(
        models.SupplyChainSupplier.created_at.desc()
    ).all()
    products = db.query(models.Product).order_by(models.Product.id).all()
    return {
        "products": [{
            "id": p.id,
            "name_en": p.name_en,
            "name_ko": p.name_ko,
            "price": float(p.price or 0)
        } for p in products],
        "suppliers": [{
            "id": str(s.id),
            "username": s.username,
            "company_name": s.company_name,
            "is_active": bool(s.is_active),
            "allocation_pct": float(s.allocation_pct or 25.00),
            "product_ids": [p.product_id for p in s.products],
            "temp_code": s.temp_code,
            "temp_code_expires": format_dt(s.temp_code_expires),
            "secure_link": _secure_link(s),
            "created_at": format_dt(s.created_at)
        } for s in suppliers]
    }


@app.post("/api/admin/suppliers")
def admin_create_supplier(req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    import secrets as _secrets
    company_name = str(req.get("company_name", "")).strip()
    if not company_name:
        raise HTTPException(status_code=400, detail="Company name is required")
    base = str(req.get("username", "")).strip() or company_name
    username = base
    while db.query(models.SupplyChainSupplier).filter(models.SupplyChainSupplier.username == username).first():
        username = f"{base}_{_secrets.token_hex(2)}"
    supplier = models.SupplyChainSupplier(
        username=username,
        password_hash=None,
        company_name=company_name,
        is_active=True,
        access_key=_secrets.token_urlsafe(16),
        allocation_pct=Decimal(str(req.get("allocation_pct", 25.00)))
    )
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    _apply_supplier_products(db, supplier, req.get("product_ids"))
    db.add(models.AdminLog(
        admin_id=current_user.id,
        target_type="SUPPLIER",
        target_id=str(supplier.id),
        action="SUPPLIER_CREATE",
        new_value=f"Created supplier: {company_name} ({float(supplier.allocation_pct or 25.00)}%)"
    ))
    db.commit()
    return {
        "id": str(supplier.id),
        "username": supplier.username,
        "company_name": supplier.company_name,
        "is_active": True,
        "allocation_pct": float(supplier.allocation_pct or 25.00),
        "secure_link": _secure_link(supplier)
    }


@app.patch("/api/admin/suppliers/{supplier_id}")
def admin_update_supplier(supplier_id: str, req: dict, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    supplier = db.query(models.SupplyChainSupplier).filter(models.SupplyChainSupplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    if "company_name" in req:
        supplier.company_name = str(req.get("company_name", "")).strip() or supplier.company_name
    if "allocation_pct" in req:
        supplier.allocation_pct = Decimal(str(req.get("allocation_pct", 25.00)))
    if "is_active" in req:
        supplier.is_active = bool(req.get("is_active"))
    if "product_ids" in req:
        _apply_supplier_products(db, supplier, req.get("product_ids"))
    db.commit()
    return {"id": str(supplier.id), "username": supplier.username, "company_name": supplier.company_name,
            "is_active": bool(supplier.is_active), "allocation_pct": float(supplier.allocation_pct or 25.00)}


@app.post("/api/admin/suppliers/{supplier_id}/code")
def admin_generate_supplier_code(supplier_id: str, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    if not crud.is_admin(current_user):
        raise HTTPException(status_code=403, detail="Unauthorized")
    supplier = db.query(models.SupplyChainSupplier).filter(models.SupplyChainSupplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    supplier.temp_code = _random_temp_code()
    supplier.temp_code_expires = datetime.now(timezone.utc) + timedelta(minutes=TEMP_CODE_MINUTES)
    db.commit()
    db.refresh(supplier)
    return {
        "id": str(supplier.id),
        "temp_code": supplier.temp_code,
        "temp_code_expires": format_dt(supplier.temp_code_expires),
        "secure_link": _secure_link(supplier)
    }
