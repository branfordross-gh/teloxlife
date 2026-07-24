from fastapi import FastAPI, Depends, HTTPException, status, Body
from pydantic import BaseModel, EmailStr
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from uuid import UUID
import os, smtplib
from decimal import Decimal
import database, models, schemas, crud, auth, logic
app = FastAPI(title="TeloxLife API", description="Multi-Level Sales & Distribution Network API")
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "html")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
def get_current_member(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    credentials_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")
    try:
        payload = auth.jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        email: str = payload.get("sub")
        if email is None: raise credentials_exception
    except auth.JWTError:
        raise credentials_exception
    user = crud.get_member_by_email(db, email=email)
    if user is None: raise credentials_exception
    return user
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
    auth.send_email_verification(req.email, code)
    return {"message": "Verification code sent"}
@app.post("/api/auth/verify-and-register")
def verify_and_register(req: schemas.EmailVerificationConfirm, db: Session = Depends(database.get_db)):
    verification = db.query(models.EmailVerification).filter(models.EmailVerification.email == req.email, models.EmailVerification.verification_code == req.verification_code, models.EmailVerification.purpose == req.purpose, models.EmailVerification.is_used == False).first()
    if not verification: raise HTTPException(status_code=400, detail="Invalid verification code")
    if verification.expires_at < datetime.now(timezone.utc): raise HTTPException(status_code=400, detail="Verification code expired")
    db_user = crud.get_member_by_email(db, email=req.email)
    if db_user: raise HTTPException(status_code=400, detail="Email already registered")
    verification.is_used = True
    member_data = schemas.MemberCreate(email=req.email, password=req.password, sponsor_id=req.sponsor_id)
    member = crud.create_member(db=db, member=member_data)
    transaction = models.Transaction(member_id=member.id, tx_type='SIGNUP', amount=0, description='User registration successful')
    db.add(transaction)
    db.commit()
    return {"message": "Registration successful, please login"}
@app.post("/api/auth/register", response_model=schemas.MemberResponse)
def register(member: schemas.MemberCreate, db: Session = Depends(database.get_db)):
    db_user = crud.get_member_by_email(db, email=member.email)
    if db_user: raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_member(db=db, member=member)
@app.post("/api/auth/login", response_model=schemas.Token)
def login(credentials: schemas.LoginRequest, db: Session = Depends(database.get_db)):
    user = crud.get_member_by_email(db, credentials.email)
    if not user or not auth.verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    transaction = models.Transaction(member_id=user.id, tx_type='LOGIN', amount=0, description='User logged in')
    db.add(transaction)
    db.commit()
    access_token = auth.create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}
@app.get("/api/auth/me", response_model=schemas.MemberResponse)
def get_me(current_user: models.Member = Depends(get_current_member)):
    return current_user
@app.get("/api/auth/logout")
def logout(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    transaction = models.Transaction(member_id=current_user.id, tx_type='LOGOUT', amount=0, description='User logged out')
    db.add(transaction)
    db.commit()
    return {"message": "Logged out successfully"}
@app.post("/api/auth/request-password-reset")
def request_password_reset(req: schemas.EmailVerificationCreate, db: Session = Depends(database.get_db)):
    user = crud.get_member_by_email(db, email=req.email)
    if not user: raise HTTPException(status_code=404, detail="Email not found")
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
    if not verification or verification.expires_at < datetime.now(timezone.utc): raise HTTPException(status_code=400, detail="Invalid or expired code")
    user = crud.get_member_by_email(db, email=req.email)
    if not user: raise HTTPException(status_code=404, detail="User not found")
    user.hashed_password = auth.get_password_hash(req.password)
    verification.is_used = True
    transaction = models.Transaction(member_id=user.id, tx_type='PASSWORD_RESET', amount=0, description='Password reset successful')
    db.add(transaction)
    db.commit()
    return {"message": "Password updated successfully"}
@app.post("/api/network/tree")
def get_network_tree(db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    def build_node(m_id):
        member = crud.get_member_by_id(db, m_id)
        if not member: return None
        children = crud.get_placed_children(db, m_id)
        parent = crud.get_member_by_id(db, member.sponsor_id) if member.sponsor_id else None
        return {
            "email": member.email,
            "telox_id": member.telox_id,
            "rank": member.rank,
            "sales": float(member.accumulated_sales),
            "income": float(member.accumulated_income),
            "parent_name": parent.email.split('@')[0] if parent else "TeloxLife",
            "left": build_node(next((c.id for c in children if c.position == 'LEFT'), None)),
            "right": build_node(next((c.id for c in children if c.position == 'RIGHT'), None))
        }
    return build_node(current_user.id)
class InviteSchema(BaseModel):
    email: EmailStr
@app.post("/api/network/invite")
def invite_member(req: InviteSchema, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    registration_link = f"http://localhost:8001/register?sponsor_code={current_user.telox_id}"
    msg = MIMEMultipart()
    msg['From'] = 'TeloxLife <intellibon@gmail.com>'
    msg['To'] = req.email
    msg['Subject'] = 'Join TeloxLife'
    body = f'<html><body><h2>Join TeloxLife</h2><p>You have been invited!</p><a href="{registration_link}">Complete Registration</a></body></html>'
    msg.attach(MIMEText(body, 'html'))
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login('intellibon@gmail.com', 'zkqo rdqg pwnq yayl')
        server.sendmail('intellibon@gmail.com', req.email, msg.as_string())
        server.quit()
        return {"message": "Invitation sent"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
@app.get("/api/products")
def get_products(db: Session = Depends(database.get_db)):
    products = db.query(models.Product).all()
    return [{"id": p.id, "name_en": p.name_en, "name_ko": p.name_ko, "description": p.description, "price": float(p.price), "m_volume": float(p.m_volume)} for p in products]
@app.post("/api/admin/simulate-sale")
def simulate_sale(member_id: UUID, amount: float, db: Session = Depends(database.get_db)):
    member = crud.get_member_by_id(db, member_id)
    if not member: raise HTTPException(status_code=404, detail="Member not found")
    member.accumulated_sales += Decimal(str(amount))
    telox_telox_telox_logic.distribute_dividends(member, amount, db)
    telox_telox_telox_logic.check_and_update_rank(member, db)
    db.commit()
    return {"message": "Sale processed", "new_rank": member.rank}
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    file_path = os.path.join(FRONTEND_DIR, full_path)
    if os.path.isfile(file_path): return FileResponse(file_path)
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
@app.get("/")
def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
