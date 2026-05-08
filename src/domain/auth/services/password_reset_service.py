import logging
from datetime import datetime, timezone
import hmac
from src.core.config import settings
from src.core.jwt import TokenError, create_password_reset_token, decode_token
from src.domain.auth.email_service import send_otp_email, send_password_reset_email
from fastapi import HTTPException, status,BackgroundTasks
from sqlalchemy import select, update,delete
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.security import create_password_reset_otp, verify_password
from src.models.refresh_token import RefreshToken
from src.models.user import User, Password
from src.schemas.auth import PasswordResetOTPResponse, VerifyPasswordResetOTPRequest
from src.schemas.user import  ForgetPasswordRequest, ResetPasswordRequest
from src.core.security import hash
from sqlalchemy.orm import selectinload
from src.domain.redis.service import CacheService
from src.domain.redis.utils import password_otp_key ,password_reset_token,user_from_email_key, version_key
from src.domain.auth.utils import (
    _hash_token,
)


logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()



async def forget_password(
    data: ForgetPasswordRequest,
    background_tasks: BackgroundTasks ,
    db: AsyncSession,
):
    result = await db.execute(
        select(User)
        .options(selectinload(User.password))
        .where(User.email == str(data.email).lower())
    )
    user = result.scalar_one_or_none()

    if user:
        try:
            if not user.password:
                raise ValueError("User is registered via OAuth and does not have a password")

            user_id = str(user.id)
            otp_key = password_otp_key(user_id)
            if await CacheService.exists(otp_key):
                raise HTTPException(
                    status_code=429,
                    detail="OTP already sent. Please wait."
                    )
            # 1️⃣ Generate OTP
            password_reset_otp: PasswordResetOTPResponse = create_password_reset_otp(user_id)

            user_email_key = user_from_email_key(user.email)
            await CacheService.set(
                user_email_key,
                str(user.id),
                ttl= (settings.PASSWORD_RESET_OTP_EXPIRE_MINUTES*60)
            )
            
            # 2️⃣ Store OTP in Redis (hashed)
            await CacheService.set(
                otp_key,
                _hash_token(password_reset_otp.otp),
                ttl=settings.PASSWORD_RESET_OTP_EXPIRE_MINUTES * 60  # ⚠️ seconds
            )

            # 3️⃣ Send email
            background_tasks.add_task(
                send_otp_email,
                user.email,
                password_reset_otp.otp
            )

            logger.info("Password reset OTP created and email sent for user_id: %s", user.id)

        except ValueError as ve:
            logger.warning("Password reset requested for OAuth user: %s", data.email)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(ve),
            )
        ################### NEED to be properly handled ###########################
        # except Exception as e:
        #     logger.error("Error creating password reset OTP for email %s: %s", data.email, e)
        #     raise HTTPException(
        #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        #         detail=f"{e}",
        #     )

    # 🔐 Prevent user enumeration
    logger.info("Password reset requested for email: %s", data.email)

    return "If an account with that email exists, a password reset OTP has been sent."

async def verify_password_reset_otp(
    data: VerifyPasswordResetOTPRequest,
    db: AsyncSession
) -> str:

    email = str(data.email).lower()

    # 1️⃣ Get user_id from Redis
    user_email_key = user_from_email_key(email)
    user_id = await CacheService.get(user_email_key)

    if not user_id:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OTP",
        )

    # 2️⃣ Get OTP from Redis
    otp_key = password_otp_key(user_id)
    stored_hash = await CacheService.get(otp_key)

    if not stored_hash:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OTP",
        )

    # 3️⃣ Compare securely
    otp_hash = _hash_token(data.otp)

    if not hmac.compare_digest(stored_hash, otp_hash):
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OTP",
        )

    # 4️⃣ Generate reset token
    token, expire = create_password_reset_token(user_id, email)

    token_key = password_reset_token(user_id)

    # 5️⃣ Store token in Redis
    await CacheService.set(
        token_key,
        _hash_token(token),
        ttl=int((expire - datetime.now(timezone.utc)).total_seconds())
    )

    # 6️⃣ Cleanup (important)
    await CacheService.delete(otp_key)
    await CacheService.delete(user_email_key)

    logger.info("OTP verified for email: %s", email)

    return token

async def reset_password(
    data: ResetPasswordRequest,
    token: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession
) -> bool:

    try:
        payload = decode_token(token.credentials, expected_type="password_reset")
    except TokenError as e:
        logger.error("Invalid password reset token: %s", e)
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired password reset token",
        )

    user_id = payload["sub"]
    email = payload["email"]

    token_key = password_reset_token(user_id)

    # 1️⃣ Get token from Redis
    stored_hash = await CacheService.get(token_key)

    if not stored_hash:
        logger.error("Token not found or expired in Redis")
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired password reset token",
        )

    # 2️⃣ Compare securely
    token_hash = _hash_token(token.credentials)

    if not hmac.compare_digest(stored_hash, token_hash):
        logger.error("Token mismatch")
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired password reset token",
        )

    # 3️⃣ Update password in DB
    new_hashed_password = hash(data.new_password)

    await db.execute(
        update(Password)
        .where(Password.user_id == user_id)
        .values(hashed_password=new_hashed_password)
    )
    await db.execute(
        delete(RefreshToken)
        .where(RefreshToken.user_id == user_id)
    )
    await db.commit()
    
    current_version = await CacheService.get(version_key(user_id))
    current_version = int(current_version) if current_version else 0
    
    await CacheService.set_always(version_key(user_id), current_version + 1)

    # 4️⃣ Delete token (one-time use)
    await CacheService.delete(token_key)

    # 5️⃣ Send notification email
    time_now = datetime.now(timezone.utc)

    background_tasks.add_task(
        send_password_reset_email,
        email,
        time_now
    )

    logger.info("Password reset successful for user_id: %s", user_id)

    return True


async def change_password(
    user: User,
    current_password: str,
    new_password: str,
    db: AsyncSession
) -> bool:
    
    password = await db.execute(
        select(Password)
        .where(Password.user_id == user.id)
    )
    password = password.scalar_one_or_none()
    
    if not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User does not have a password set (OAuth user)",
        )

    if not verify_password(current_password, password.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    new_hashed_password = hash(new_password)

    await db.execute(
        update(Password)
        .where(Password.user_id == user.id)
        .values(hashed_password=new_hashed_password)
    )
    await db.execute(
        delete(RefreshToken)
        .where(RefreshToken.user_id == user.id)
    )
    await db.commit()

    current_version = await CacheService.get(version_key(str(user.id)))
    current_version = int(current_version) if current_version else 0
    
    await CacheService.set_always(version_key(str(user.id)), current_version + 1)

    return True