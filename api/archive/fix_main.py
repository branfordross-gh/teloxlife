import os

with open('main.py', 'r') as f:
    lines = f.readlines()

new_header = [
    "from pydantic import BaseModel, EmailStr\n",
    "from email.mime.text import MIMEText\n",
    "from email.mime.multipart import MIMEMultipart\n",
    "from fastapi import FastAPI, Depends, HTTPException, status, Body\n",
    "from fastapi.security import OAuth2PasswordBearer\n",
    "from fastapi.responses import FileResponse\n",
    "from sqlalchemy.orm import Session\n",
    "from datetime import datetime, timedelta, timezone\n",
    "from uuid import UUID\n",
    "import os, smtplib\n",
    "from decimal import Decimal\n",
    "\n",
    "import database, models, schemas, crud, auth, telox_logic.n",
    "\n",
    'app = FastAPI(title="TeloxLife API", description="Multi-Level Sales & Distribution Network API")\n',
    'FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "html")\n',
    'oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")\n',
    "\n"
]

# Keep only the function definitions, skipping old imports/headers/app defs
filtered_lines = []
skip = False
for line in lines:
    if line.startswith('from ') or line.startswith('import ') or 'app = FastAPI' in line or 'FRONTEND_DIR' in line or 'oauth2_scheme' in line:
        continue
    filtered_lines.append(line)

with open('main.py', 'w') as f:
    f.writelines(new_header + filtered_lines)
