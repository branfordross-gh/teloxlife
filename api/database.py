import os
import logging
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:a1066727@127.0.0.1/teloxlife"
)

# Log the active DATABASE_URL on startup (password masked)
def _mask_url(url):
    if '@' in url and '://' in url:
        prefix, rest = url.split('@', 1)
        proto_user = prefix.split('://')
        if len(proto_user) == 2:
            return proto_user[0] + "://" + proto_user[1].split(':')[0] + ":****@" + rest
    return url

logging.info("Database URL: %s", _mask_url(SQLALCHEMY_DATABASE_URL))

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
