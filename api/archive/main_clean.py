from pydantic import BaseModel, EmailStr
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from uuid import UUID
import os
import smtplib

import database, models, schemas, crud, auth

app = FastAPI(title="TeloxLife API", description="Multi-Level Sales & Distribution Network API")
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "html")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

class InviteSchema(BaseModel):
    email: EmailStr

def send_invite_email(email, sponsor_id):
    msg = MIMEMultipart()
    msg["Subject"] = "Join TeloxLife"
    msg["From"] = "intellibon@gmail.com"
    msg["To"] = email
    body = f"Invitation code: {sponsor_id}"
    msg.attach(MIMEText(body, "plain"))
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login("intellibon@gmail.com", "zkqo rdqg pwnq yayl")
    server.sendmail("intellibon@gmail.com", email, msg.as_string())
    server.quit()

@app.post("/api/network/invite")
def invite_member(req: InviteSchema, db: Session = Depends(database.get_db), current_user: models.Member = Depends(get_current_member)):
    try:
        send_invite_email(req.email, current_user.telox_id)
        return {"message": "Invitation sent"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ... (I will need to re-add the rest of the endpoints here, but this is a start)
