"""Authentication business logic — register, login, refresh, logout."""

from schemas.user import UserRegisterRead
import hashlib
import logging
from datetime import datetime
import uuid
from pydantic import EmailStr
from sqlalchemy.exc import IntegrityError
from fastapi import Depends, HTTPException, status
from sqlalchemy import select, update
from db.session import get_db
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from core.jwt import TokenError, create_access_token, create_refresh_token, decode_token
from core.security import verify_password
from models.refresh_token import RefreshToken
from models.user import User, Profile
from schemas.auth import TokenResponse
from schemas.user import UserCreate
from core.security import hash
import re

logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()

# ── Helpers ─────────────────────────────────────────────────────

def _hash_token(raw_token: str) -> str:
    """SHA-256 hash of the raw refresh token for DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

def _is_phone_number(phone_number: str) -> bool:
    """Check if the phone number is a valid Egyptian phone number."""
    return re.match(r"^01[0125][0-9]{8}$", phone_number)


def _is_valid_email(email: str) -> bool:
    """Check if the email is a valid email address."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.fullmatch(pattern, email))

# ── Service Functions ───────────────────────────────────────────

async def register_user(data: UserCreate, db: AsyncSession):
    """Create a new user account.

    Raises HTTPException 400 if email/username already taken.
    """
    user = User(
        email=data.email,
        username=data.username,
        hashed_password=hash(data.password), 
        role=data.role,
    )
    profile = Profile(
        first_name=data.first_name,
        last_name=data.last_name,
        phone_number=data.phone_number,
    )
    user.profile = profile
    try:
        db.add(user)
        await db.commit()  
        await db.refresh(user)
    except IntegrityError as e:
        await db.rollback()
        error=str(e)
        if re.search(r"UNIQUE constraint failed: users.email", error):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )
        elif re.search(r"UNIQUE constraint failed: users.username", error):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,    
                detail="Username already registered",
            )
        elif re.search(r"UNIQUE constraint failed: profiles.phone_number", error):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,        
                detail="Phone number already registered",
            )
        else:
            logger.error(error)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,    
                detail="Some error occurred during registration",
            )

    logger.info("New user registered: %s", user.email)
    return user.id


async def authenticate_user(email: str, password: str, db: AsyncSession) -> TokenResponse:
    """Validate credentials and return a token pair.

    Raises HTTPException 401 on bad credentials.
    """
    if _is_phone_number(email):
        result = await db.execute(select(User).join(Profile).where(Profile.phone_number == email))
    elif _is_valid_email(email):
        result = await db.execute(select(User).where(User.email == email))
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email or password",
        )
    
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.hashed_password):
        logger.warning("Failed login attempt for: %s", email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    # Generate tokens
    access_token = create_access_token(str(user.id))
    raw_refresh, jti, expire = create_refresh_token(str(user.id))

    # Store hashed refresh token
    refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=_hash_token(raw_refresh),
        jti=jti,
        expires_at=expire,
    )
    db.add(refresh_record)
    await db.commit()

    logger.info("User logged in: %s", email)
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
    )


async def refresh_tokens(raw_refresh_token: str, db: AsyncSession) -> TokenResponse:
    """
    Rotate the refresh token and return a new token pair.
    """
    try:
        payload = decode_token(raw_refresh_token, expected_type="refresh")
    except TokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    jti = payload["jti"]
    user_id = payload["sub"]
    hash_token = _hash_token(raw_refresh_token)

    # Revoke token
    result = await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.jti == jti,
                RefreshToken.token_hash == hash_token ,
                RefreshToken.revoked == False,
            )
            .values(revoked=True)
        )
    if result.rowcount != 1:
        logger.warning("Refresh token reuse detected for user %s", user_id)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    
    await db.commit()

    result = await db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
    token_record = result.scalar_one_or_none()

    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token not found",
        )

    # Check expiration (extra guard)
    if token_record.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired",
        )

    # ── Rotate ──────────────────────────────────────────────
    # Issue new pair
    new_access = create_access_token(user_id)
    new_raw_refresh, new_jti, expire = create_refresh_token(user_id)

    new_record = RefreshToken(
        user_id=token_record.user_id,
        token_hash=_hash_token(new_raw_refresh),
        jti=new_jti,
        expires_at=expire,
    )
    db.add(new_record)
    await db.commit()

    logger.info("Refresh token rotated for user %s", user_id)
    return TokenResponse(
        access_token=new_access,
        refresh_token=new_raw_refresh,
    )


async def logout(raw_refresh_token: str, db: AsyncSession)-> None:
    """Revoke the given refresh token."""
    try:
        payload = decode_token(raw_refresh_token, expected_type="refresh")
    except TokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    user_id = payload["sub"]
    jti = payload["jti"]
    hash_token = _hash_token(raw_refresh_token)

    # Revoke token
    result = await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.jti == jti,
                RefreshToken.token_hash == hash_token ,
                RefreshToken.revoked == False,
            )
            .values(revoked=True)
        )
    if result.rowcount != 1:
        logger.warning("Refresh token reuse detected for user %s", user_id)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    
    await db.commit()   

    logger.info("User logged out, token jti=%s revoked", jti)


async def get_current_user(
    token: str = Depends(http_bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """FastAPI dependency — extracts and validates the access token, returns the User.
    Raises HTTPException 401 if the token is invalid or the user does not exist.
    """
    try:
        payload = decode_token(token.credentials, expected_type="access")
    except TokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )

    user_id = uuid.UUID(payload["sub"])
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    return user
