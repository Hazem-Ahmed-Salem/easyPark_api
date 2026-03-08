"""Authentication business logic — register, login, refresh, logout."""

import logging
from datetime import datetime, timezone
import uuid
from src.models.user import UserRole
from sqlalchemy.exc import IntegrityError
from fastapi import Depends, HTTPException, status
from sqlalchemy import select, update
from src.db.session import get_db
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import TokenError, create_access_token, create_refresh_token, decode_token
from src.core.security import verify_password
from src.models.refresh_token import RefreshToken
from src.models.user import User, Profile , Password
from src.schemas.auth import TokenResponse
from src.schemas.user import AdminCreate, UserCreate
from src.core.security import hash
from sqlalchemy.orm import selectinload
from src.domain.auth.utils import (
    _hash_token,
    _is_phone_number,
    _is_valid_email,
    _is_strong_password,
    )

logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()

# ── Service Functions ───────────────────────────────────────────

async def register_user(data: UserCreate, db: AsyncSession):
    """Create a new user account.

    Raises HTTPException 400 if email/username already taken.
    """
    try:
        if data.role == UserRole.ADMIN:
            raise ValueError("Cannot register as admin")
        elif not _is_strong_password(data.password):
            raise ValueError("Password must be at least 8 characters long and include uppercase, lowercase, number, and special character.")
        user = User(
            email=data.email,
            username=data.username,
            role=UserRole(data.role),
        )

        db.add(user)
        await db.flush()  # gets user.id without committing

        hashed_password = hash(data.password)

        password = Password(
            user_id=user.id,
            hashed_password=hashed_password,
        )

        profile = Profile(
            user_id=user.id,
            first_name=data.first_name,
            last_name=data.last_name,
            phone_number=data.phone_number,
        )

        db.add_all([password, profile])

        await db.commit()
        await db.refresh(user)

    except IntegrityError as e:
        await db.rollback()
        constraint = e.orig.__cause__.constraint_name
        if constraint == "ix_users_email":
            raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

        elif constraint == "ix_users_username":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered",
            )

        elif constraint == "profiles_phone_number_key":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already registered",
            )

        else:
            logger.error(e)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Registration failed {constraint}",
            )
    except ValueError as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,    
            detail=str(e),
        )
    logger.info("New user registered: %s", user.email)
    return user.id


async def register_admin_user(data: AdminCreate,user: User, db: AsyncSession):
    """Create a new ADMIN user.

    Raises HTTPException 400 if email/username/phone already taken.
    """

    try:
        if user.role is not UserRole.ADMIN:
            raise ValueError("Only admins can register new admin users")
        elif not _is_strong_password(data.password):
            raise ValueError("Password must be at least 8 characters long and include uppercase, lowercase, number, and special character.")
        user = User(
            email=data.email,
            username=data.username,
            role=UserRole.ADMIN, 
        )

        db.add(user)
        await db.flush()  # get user.id without committing

        hashed_password = hash(data.password)

        password = Password(
            user_id=user.id,
            hashed_password=hashed_password,
        )

        profile = Profile(
            user_id=user.id,
            first_name=data.first_name,
            last_name=data.last_name,
            phone_number=data.phone_number,
        )

        db.add_all([password, profile])

        await db.commit()
        await db.refresh(user)

    except IntegrityError as e:
        await db.rollback()

        constraint = getattr(getattr(e.orig, "__cause__", None), "constraint_name", None)

        if constraint == "ix_users_email":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        elif constraint == "ix_users_username":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered",
            )

        elif constraint == "profiles_phone_number_key":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already registered",
            )

        else:
            logger.error(e)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Admin registration failed {constraint}",
            )

    logger.info("New admin registered: %s", user.email)

    return user.id


async def authenticate_user(email: str, password: str, db: AsyncSession) -> TokenResponse:
    """Validate credentials and return a token pair.

    Raises HTTPException 401 on bad credentials.
    """
    query = select(User).options(selectinload(User.password))
    
    if _is_phone_number(email):
        result = await db.execute(query.join(Profile).where(Profile.phone_number == email))
    elif _is_valid_email(email):
        result = await db.execute(query.where(User.email == email))
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email or password",
        )
    
    user = result.scalar_one_or_none()
    if not user or not verify_password(password,user.password.hashed_password):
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
            select(RefreshToken)
            .where(
                RefreshToken.jti == jti,
                RefreshToken.token_hash == hash_token ,
                RefreshToken.revoked == False,
            )
        )
    
    token_record = result.scalar_one_or_none()
    
    if token_record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    if token_record.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired",
        )
     
    # revoke old token
    token_record.revoked = True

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
