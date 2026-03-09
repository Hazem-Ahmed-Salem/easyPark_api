"""Authentication business logic — register, login, refresh, logout."""

import logging
from datetime import datetime, timedelta, timezone
import uuid
from src.domain.auth.email_service import send_otp_email, send_password_reset_email
from src.domain.auth.error import handle_integrity_error
from src.models.user import UserRole
from sqlalchemy.exc import IntegrityError
from fastapi import Depends, HTTPException, status
from sqlalchemy import select, update,delete
from src.db.session import get_db
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import TokenError, create_access_token,  create_refresh_token, decode_token
from src.core.security import create_password_reset_otp, verify_password
from src.models.refresh_token import RefreshToken
from src.models.user import User, Profile , Password
from src.models.password_reset_otp import PasswordResetOTP
from src.schemas.auth import PasswordResetOTPResponse, TokenResponse
from src.schemas.user import AdminCreate, ForgetPasswordRequest, ResetPasswordRequest, UserCreate
from src.core.security import hash
from sqlalchemy.orm import selectinload
from src.domain.auth.utils import (
    _hash_token,
    _is_phone_number,
    _is_valid_email,
    check_otp_rate_limit,
    validate_password_strength
)


logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()

# ── Service Functions ───────────────────────────────────────────
async def create_user(
    db: AsyncSession,
    email: str,
    username: str,
    role: UserRole,
) -> User:
    try:
        if role == UserRole.ADMIN:
            raise ValueError("Cannot register as admin")

        user = User(
            email=email,
            username=username,
            role=role,
        )

        db.add(user)
        await db.flush()
    except IntegrityError as e:
        await db.rollback()
        raise handle_integrity_error(e)

    return user

async def create_password(
    db: AsyncSession,
    user_id: uuid.UUID,
    password: str,
) -> None:

    validate_password_strength(password)

    hashed_password = hash(password)

    password_obj = Password(
        user_id=user_id,
        hashed_password=hashed_password,
    )

    db.add(password_obj)

async def create_profile(
    db: AsyncSession,
    user_id: uuid.UUID,
    first_name: str,
    last_name: str,
    phone_number: str | None = None,
) -> None:

    profile = Profile(
        user_id=user_id,
        first_name=first_name,
        last_name=last_name,
        phone_number=phone_number,
    )

    db.add(profile)

async def register_regular_user(data: UserCreate, db: AsyncSession):

    try:
        user = await create_user(
            db=db,
            email=data.email,
            username=data.username,
            role=UserRole(data.role),
        )

        await create_password(
            db=db,
            user_id=user.id,
            password=data.password,
        )

        await create_profile(
            db=db,
            user_id=user.id,
            first_name=data.first_name,
            last_name=data.last_name,
        )

        await db.commit()
        await db.refresh(user)

    except IntegrityError as e:
        await db.rollback()
        raise handle_integrity_error(e)

    return user.id


async def register_google_user(
    db: AsyncSession,
    email: str,
    first_name: str,
    last_name: str,
) -> uuid.UUID:
    query = select(User).where(User.email == email)
    result = await db.execute(query)
    existing_user = result.scalar_one_or_none()
    if existing_user:
        return existing_user.id
    else:
        user = await create_user(
            db=db,
            email=email,
            username=email.split("@")[0],
            role=UserRole.DRIVER,
        )

        await create_profile(
            db=db,
            user_id=user.id,
            first_name=first_name,
            last_name=last_name,
            phone_number=None,
        )

        await db.commit()

        return user.id


async def register_admin_user(data: AdminCreate,user: User, db: AsyncSession):
    """
    Create a new ADMIN user.
    """

    try:
        if user.role is not UserRole.ADMIN:
            raise ValueError("Only admins can register new admin users")
        
        user = await create_user(
            db=db,
            email=data.email,
            username=data.username,
            role=UserRole.ADMIN,
        )
        await create_password(
            db=db,
            user_id=user.id,
            password=data.password,
        )

        await create_profile(
            db=db,
            user_id=user.id,
            first_name=data.first_name,
            last_name=data.last_name,
            phone_number=data.phone_number,
        )

        await db.commit()
        await db.refresh(user)

    except IntegrityError as e:
        await db.rollback()
        raise handle_integrity_error(e)
    
    logger.info("New admin registered: %s", user.email)

    return user.id

async def forget_password(data: ForgetPasswordRequest,background_tasks: BackgroundTasks,db: AsyncSession ):
        user = await db.execute(select(User).options(selectinload(User.password)).where(User.email == data.email))
        user = user.scalar_one_or_none()
        if user:
            await check_otp_rate_limit(user.id, db)
            try: 
                if not user.password:
                    raise ValueError("User is registered via OAuth and does not have a password")
                password_reset_otp: PasswordResetOTPResponse = create_password_reset_otp(str(user.id))
                otp_record = PasswordResetOTP(
                    user_id=user.id,
                    otp=_hash_token(password_reset_otp.otp),
                    expires_at=password_reset_otp.expires_at,
                )
                db.add(otp_record)
                await db.commit()
                background_tasks.add_task(
                    send_otp_email,
                    user.email,
                    password_reset_otp.otp
                )
            except ValueError as ve:
                logger.warning("Password reset requested for OAuth user: %s", data.email)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=str(ve),
                )
            except Exception as e:
                logger.error("Error creating password reset OTP for email %s: %s", data.email, e)
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Could not create password reset OTP{str(e)}",
                )

        logger.info("Password reset requested for email: %s", data.email)
        return {"message": "If an account with that email exists, a password reset link has been sent.",}

async def reset_password(data:ResetPasswordRequest, background_tasks: BackgroundTasks, db: AsyncSession) -> str:
    otp_hash = _hash_token(data.otp)
    otp_record = await db.execute(
        select(PasswordResetOTP)
        .where(
            PasswordResetOTP.user.has(email=data.email),
            PasswordResetOTP.otp == otp_hash,
            PasswordResetOTP.expires_at > datetime.now(timezone.utc),
        )
    )
    otp_record = otp_record.scalar_one_or_none()

    if not otp_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP",
        )

    user_id = otp_record.user_id
    new_hashed_password = hash(data.new_password)

    await db.execute(
        update(Password)
        .where(Password.user_id == user_id)
        .values(hashed_password=new_hashed_password)
    )
    time = datetime.now(timezone.utc)
    
    background_tasks.add_task(
            send_password_reset_email,
            data.email,
            time.strftime("%Y-%m-%d %H:%M:%S UTC")
            )

    await db.execute(
        delete(PasswordResetOTP)
        .where(PasswordResetOTP.user_id == user_id)
    )
    await db.commit()

    logger.info("Password reset successful for user_id: %s", user_id)
    return user_id
    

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

