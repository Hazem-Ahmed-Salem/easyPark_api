"""Authentication business logic — register, login, refresh, logout."""

import logging
from fastapi import HTTPException, status
from sqlalchemy import select, update
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import  create_access_token,  create_refresh_token
from src.core.security import  create_email_verification_otp, verify_password
import hmac
from src.models.refresh_token import RefreshToken
from src.models.user import User, Profile 
from src.domain.redis.service import CacheService
from src.domain.redis.utils import email_otp_key,email_cooldown_key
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
from src.core.config import settings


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
    access_token = await create_access_token(str(user.id))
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


async def request_email_verification_otp(user: User) -> str:
    user_id = str(user.id)

    otp_key = email_otp_key(user_id)
    cooldown_key=email_cooldown_key(user_id)

    # 1️⃣ Check cooldown
    if await CacheService.exists(cooldown_key):
        raise HTTPException(
            status_code=429,
            detail="Please wait before requesting another OTP"
        )

    # 2️⃣ Generate OTP
    otp: EmailVerificationOTPResponse = create_email_verification_otp(user_id)

    # 3️⃣ Store OTP in Redis (hashed)
    await CacheService.set(
        otp_key,
        _hash_token(otp.otp),
        ttl=settings.EMAIL_OTP_EXPIRY_SECONDS
    )

    # 4️⃣ Set cooldown
    await CacheService.set(
        cooldown_key,
        "1",
        ttl=settings.EMAIL_OTP_COOLDOWN
    )

    return otp.otp

async def verify_email_verification_otp(
    data: VerifyEmailVerificationOTPRequest,
    user: User,
    db: AsyncSession
) -> bool:

    user_id = str(user.id)

    otp_key = email_otp_key(user_id)

    # 1️⃣ Get stored OTP hash
    stored_hash = await CacheService.get(otp_key)

    if not stored_hash:
        return False  # expired or not found

    # 3️⃣ Compare OTP
    otp_hash = _hash_token(data.otp)

    # Timing Attack Prevention
    if not hmac.compare_digest( stored_hash, otp_hash):
        return False

    # 4️⃣ SUCCESS

    # mark user verified in DB
    await db.execute(
        update(User)
        .where(User.id == user.id)
        .values(is_verified=True)
    )

    await db.commit()

    # delete OTP (one-time use)
    await CacheService.delete(otp_key)

    logger.info("Email has been verified: %s", user.email)

    return True
