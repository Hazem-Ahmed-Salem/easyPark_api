"""Authentication business logic — register, login, refresh, logout."""

from datetime import datetime,timezone, timedelta
import logging
from fastapi import HTTPException, status
from sqlalchemy import select, update, delete
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import  create_access_token,  create_refresh_token
from src.core.security import  create_email_verification_otp, verify_password
from src.models.email_verification import EmailVerifyOTP
from src.models.refresh_token import RefreshToken
from src.models.user import User, Profile 
from src.schemas.auth import( 
    TokenResponse,
    VerifyEmailVerificationOTPRequest,
    EmailVerificationOTPResponse,
    )

from sqlalchemy.orm import selectinload
from src.domain.auth.utils import (
    _hash_token,
    _is_phone_number,
    _is_valid_email,
)


logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()


async def authenticate_user(email: str, password: str, db: AsyncSession) -> TokenResponse:
    """Validate credentials and return a token pair.

    Raises HTTPException 401 on bad credentials.
    """
    query = select(User).options(selectinload(User.password))
    email = email.strip().lower()
    if _is_phone_number(email): ## Logging in with phone number ## 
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


async def request_email_verification_otp(current_user:User, db:AsyncSession) -> str:
    """Request a new email verification OTP for the current user."""
    result = await db.execute(
        select(EmailVerifyOTP)
        .where(EmailVerifyOTP.user_id == current_user.id)
    )
    existing = result.scalar_one_or_none()

    # resend cooldown (example: 60 seconds)
    if existing:
        if existing.created_at > datetime.now(timezone.utc) - timedelta(seconds=60):
            raise HTTPException(429, "Please wait before requesting another OTP")


    otp: EmailVerificationOTPResponse = create_email_verification_otp(str(current_user.id))

        # Remove old OTPs
    await db.execute(
        delete(EmailVerifyOTP)
        .where(EmailVerifyOTP.user_id == current_user.id)
    )

        # Store new OTP
    db.add(
        EmailVerifyOTP(
            otp_hash=_hash_token(otp.otp),
            expires_at=otp.expires_at,
            user_id=current_user.id,
        )
        )
    await db.commit()
    return otp.otp

async def verify_email_verification_otp(
    data: VerifyEmailVerificationOTPRequest,
    user: User,
    db: AsyncSession
) -> bool:

    otp_hash = _hash_token(data.otp)

    result = await db.execute(
        select(EmailVerifyOTP).where(
            EmailVerifyOTP.user_id == user.id,
            EmailVerifyOTP.expires_at > datetime.now(timezone.utc),
            )
    )
        
    otp_record = result.scalar_one_or_none()

    if not otp_record :
        return False
    if otp_record.attempts >= 5:
        await db.execute(
            delete(EmailVerifyOTP)
            .where(EmailVerifyOTP.user_id == user.id)
        )
        await db.commit()
        raise HTTPException(429, "Too many failed attempts. Please request a new OTP.")
    if otp_record.otp_hash != otp_hash:
        await db.execute(
            update(EmailVerifyOTP)
            .where(EmailVerifyOTP.id == otp_record.id)
            .values(attempts=EmailVerifyOTP.attempts + 1)
        )
        await db.commit()
        return False
    

    await db.execute(
        update(User)
        .where(User.id == user.id)
        .values(is_verified=True)
    )

    await db.execute(
        delete(EmailVerifyOTP)
        .where(EmailVerifyOTP.user_id == user.id)
    )
    await db.commit()

    logger.info("Email has been verified: %s", user.email)

    return True

