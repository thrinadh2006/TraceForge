import os

import jwt

from dotenv import load_dotenv

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session

from app.database import get_db

from app.models.user1 import User
from app.models.revoked_token import RevokedToken


load_dotenv()


SECRET_KEY = os.getenv("JWT_SECRET_KEY")

ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if not SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY is not configured")

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get("sub")
        token_id = payload.get("jti")

        # Both claims are mandatory.
        if not user_id or not token_id:
            raise credentials_exception

    except jwt.InvalidTokenError:
        raise credentials_exception

    # Check persistent token revocation.
    revoked_token = (
        db.query(RevokedToken)
        .filter(RevokedToken.jti == token_id)
        .first()
    )

    if revoked_token is not None:
        raise credentials_exception

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None or not user.is_active:
        raise credentials_exception

    return user


def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.role not in ("admin", "super_admin"):

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required.",
        )

    return current_user


def require_super_admin(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.role != "super_admin":

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super administrator access is required.",
        )

    return current_user