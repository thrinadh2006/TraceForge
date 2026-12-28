from uuid import uuid4
from datetime import datetime, timezone

import os
import time
import jwt

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)

from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer

from sqlalchemy.orm import Session

from app.database import get_db

from app.models.user1 import User
from app.models.revoked_token import RevokedToken

from app.schemas.user import (
    UserCreate,
    UserResponse,
    TokenResponse
)

from app.services import auth_service

from app.dependencies.auth import get_current_user

from app.services.audit_service import record_audit

from app.core.time_utils import utc_now_naive


router = APIRouter()


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login"
)


_login_attempts: dict[str, list[float]] = {}
_registration_attempts: dict[str, list[float]] = {}
_last_limiter_prune = 0.0
_MAX_LIMITER_KEYS = 10000


def _is_rate_limited(
    store: dict[str, list[float]],
    key: str,
    limit: int,
    window_seconds: int = 60
) -> bool:

    global _last_limiter_prune

    if os.getenv("ENVIRONMENT", "development").lower() in (
        "test",
        "testing"
    ):
        return False

    now = time.monotonic()

    if now - _last_limiter_prune >= 60:

        for existing_key, timestamps in list(store.items()):

            retained = [
                timestamp
                for timestamp in timestamps
                if now - timestamp < 300
            ]

            if retained:
                store[existing_key] = retained
            else:
                store.pop(existing_key, None)

        _last_limiter_prune = now

    attempts = [
        timestamp
        for timestamp in store.get(key, [])
        if now - timestamp < window_seconds
    ]

    if len(attempts) >= limit:

        store[key] = attempts

        return True

    if key not in store and len(store) >= _MAX_LIMITER_KEYS:

        oldest_key = min(
            store,
            key=lambda existing_key: max(
                store[existing_key],
                default=0.0
            ),
        )

        store.pop(oldest_key, None)

    attempts.append(now)

    store[key] = attempts

    return False


# USER REGISTRATION
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    data: UserCreate,
    request: Request,
    db: Session = Depends(get_db)
):

    client_ip = request.client.host if request.client else "unknown"

    if _is_rate_limited(
        _registration_attempts,
        client_ip,
        10,
        300
    ):

        record_audit(
            db,
            actor=None,
            action="auth.registration_rate_limited",
            resource_type="auth",
            request_id=getattr(request.state, "request_id", None)
        )

        db.commit()

        raise HTTPException(
            status_code=429,
            detail="Too many registration attempts. Try again later."
        )

    if _is_rate_limited(
        _registration_attempts,
        data.email,
        limit=5
    ):

        record_audit(
            db,
            actor=None,
            action="auth.registration_rate_limited",
            resource_type="auth",
            details={"scope": "account"},
            request_id=getattr(request.state, "request_id", None)
        )

        db.commit()

        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many registration attempts. Please try again later."
        )

    existing_user = auth_service.get_user_by_email(
        db,
        data.email
    )

    if existing_user:

        record_audit(
            db,
            actor=None,
            action="auth.registration_conflict",
            resource_type="auth",
            details={"reason": "account_exists"},
            request_id=getattr(request.state, "request_id", None)
        )

        db.commit()

        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    user = User(
        id=str(uuid4()),
        name=data.name,
        email=str(data.email),
        hashed_password=auth_service.hash_password(data.password)
    )

    db.add(user)

    db.flush()

    record_audit(
        db,
        actor=user,
        action="user.registered",
        resource_type="user",
        resource_id=user.id,
        request_id=getattr(request.state, "request_id", None),
    )

    db.commit()

    db.refresh(user)

    return user


# USER LOGIN
@router.post(
    "/login",
    response_model=TokenResponse
)
def login_user(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    client_ip = request.client.host if request.client else "unknown"

    account_key = form_data.username.strip().lower()

    ip_limited = _is_rate_limited(
        _login_attempts,
        f"ip:{client_ip}",
        limit=30,
    )

    account_limited = _is_rate_limited(
        _login_attempts,
        f"account:{account_key}",
        limit=5,
    )

    if ip_limited or account_limited:

        record_audit(
            db,
            actor=None,
            action="auth.login_rate_limited",
            resource_type="auth",
            details={
                "scope": "ip" if ip_limited else "account"
            },
            request_id=getattr(request.state, "request_id", None)
        )

        db.commit()

        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later."
        )

    user = auth_service.authenticate_user(
        db,
        form_data.username,
        form_data.password
    )

    if user is None:

        record_audit(
            db,
            actor=None,
            action="auth.login_failed",
            resource_type="auth",
            details={"reason": "invalid_credentials"},
            request_id=getattr(request.state, "request_id", None),
        )

        db.commit()

        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = auth_service.create_access_token(user.id)

    record_audit(
        db,
        actor=user,
        action="auth.login_succeeded",
        resource_type="user",
        resource_id=user.id,
        request_id=getattr(request.state, "request_id", None),
    )

    db.commit()

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# GET CURRENT LOGGED-IN USER
@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):

    return current_user


# LOGOUT AND REVOKE JWT
@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT
)
def record_logout(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # Decode the already-validated token to obtain its claims.
    payload = jwt.decode(
        token,
        auth_service.SECRET_KEY,
        algorithms=[auth_service.ALGORITHM]
    )

    token_id = payload["jti"]

    expires_at = datetime.fromtimestamp(
        payload["exp"],
        timezone.utc
    ).replace(tzinfo=None)

    # Remove expired revocation records during logout.
    db.query(RevokedToken).filter(
        RevokedToken.expires_at <= utc_now_naive()
    ).delete(synchronize_session=False)

    # Persist this token's revocation.
    revoked_token = RevokedToken(
        jti=token_id,
        user_id=current_user.id,
        expires_at=expires_at,
    )

    db.add(revoked_token)

    record_audit(
        db,
        actor=current_user,
        action="auth.logout_succeeded",
        resource_type="user",
        resource_id=current_user.id,
        request_id=getattr(request.state, "request_id", None),
    )

    db.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )