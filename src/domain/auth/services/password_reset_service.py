import logging
from datetime import datetime, timezone
from src.core.jwt import TokenError, create_password_reset_token, decode_token
from src.domain.auth.email_service import send_otp_email, send_password_reset_email
from fastapi import HTTPException, status
from sqlalchemy import select, update,delete
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.security import create_password_reset_otp
from src.models.user import User, Password
from src.models.password_reset import PasswordResetOTP,PasswordResetToken
from src.schemas.auth import PasswordResetOTPResponse, VerifyOTPRequest
from src.schemas.user import  ForgetPasswordRequest, ResetPasswordRequest
from src.core.security import hash
from sqlalchemy.orm import selectinload
from src.domain.auth.utils import (
    _hash_token,
    check_otp_rate_limit,
)


logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()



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
                logger.info("Password reset OTP created and email sent for user_id: %s", user.id)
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
        return "If an account with that email exists, a password reset OTP has been sent."

async def verify_password_reset_otp(data: VerifyOTPRequest, db: AsyncSession) -> str:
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
    else:
        token, expire = create_password_reset_token(str(otp_record.user_id))
        pasword_token = PasswordResetToken(
            user_id=otp_record.user_id,
            token=_hash_token(token),
            expires_at=expire,
        )
        db.add(pasword_token)
        await db.delete(otp_record)
        await db.commit()

    logger.info("OTP verified for email: %s", data.email)
    return token

async def reset_password(data:ResetPasswordRequest,token:str, background_tasks: BackgroundTasks, db: AsyncSession) -> str:
    try: 
        payload = decode_token(token.credentials, expected_type="password_reset")
    except TokenError as e:
        logger.error("Invalid password reset token: %s", e)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token",
        )
    user_id = payload["sub"]
    token_record = await db.execute(
        select(PasswordResetToken)
        .where(PasswordResetToken.token == _hash_token(token.credentials),
               PasswordResetToken.expires_at > datetime.now(timezone.utc),
               PasswordResetToken.user_id == user_id,
               PasswordResetToken.user.has(email=data.email))
               )
    token_record = token_record.scalar_one_or_none()
    if not token_record:
        logger.error("Invalid or expired password reset token used")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token",
        )

    new_hashed_password = hash(data.new_password)

    await db.execute(
        update(Password)
        .where(Password.user_id == user_id,
               Password.user.has(email=data.email))
        .values(hashed_password=new_hashed_password)
    )
    await db.execute(
        delete(PasswordResetToken)
        .where(PasswordResetToken.user_id == user_id)
    )
    await db.commit()
    
    time = datetime.now(timezone.utc)
    background_tasks.add_task(
            send_password_reset_email,
            data.email,
            time.strftime("%Y-%m-%d %H:%M:%S UTC")
            )


    logger.info("Password reset successful for user_id: %s", user_id)
    return data.email

