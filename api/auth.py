from sqlalchemy.orm import Session
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
import random
import string
from email_utils import send_email_verification

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

SECRET_KEY = os.getenv("SECRET_KEY", "sixth_B04_media_jwt_ai_0003")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))  # 7 days

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def generate_alt_id():
    # Consonants excluding vowels (a, e, i, o, u) and 'y'
    consonants = 'BCDFGHJKLMNPQRSTVWXZ'
    # Generate a unique 5-character ID with no repeating characters
    while True:
        alt_id = ''.join(random.sample(consonants, k=5))
        return alt_id

def generate_verification_code():
    return ''.join(random.choices(string.digits, k=6))

def send_password_reset_email(to_email, code):
    from email_utils import send_email
    subject = "Reset your TeloxLife Password"
    body = f"<html><body><h2>Password Reset</h2><p>Your password reset code is: <strong>{code}</strong></p><p>This code will expire in 15 minutes.</p></body></html>"
    return send_email(to_email, subject, body)


def authenticate_user(db: Session, identifier: str, password: str):
    from crud import get_member_by_email_or_id
    user = get_member_by_email_or_id(db, identifier=identifier)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user
