import os

from uuid import uuid4
from datetime import datetime, timedelta, timezone

import jwt

from pwdlib import PasswordHash
from dotenv import load_dotenv

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.user1 import User


load_dotenv()

password_hash = PasswordHash.recommended()


SECRET_KEY = os.getenv("JWT_SECRET_KEY")

ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)


# Password hashing
def hash_password(password: str):

    return password_hash.hash(password)


# Password verification
def verify_password(password: str, hashed_password: str):

    return password_hash.verify(password, hashed_password)


# Find user using email
def get_user_by_email(db: Session, email: str):

    # PostgreSQL is case-sensitive (MySQL was not), so compare in lower case.
    return db.query(User).filter(func.lower(User.email) == email.lower()).first()


# Authenticate user
def authenticate_user(db: Session, email: str, password: str):

    user = get_user_by_email(db, email)

    if user is None:
        return None

    if not user.is_active:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    return user


# Generate JWT token
def create_access_token(user_id: str):

    if not SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY is not configured")

    if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
        raise RuntimeError(
            "ACCESS_TOKEN_EXPIRE_MINUTES must be greater than zero"
        )

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    # Every login receives a unique token identifier.
    token_id = str(uuid4())

    payload = {
        "sub": user_id,
        "exp": expire,
        "jti": token_id,
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token