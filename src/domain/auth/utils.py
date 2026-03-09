from fastapi import HTTPException
import re
import hashlib
from datetime import datetime, timedelta
from sqlalchemy import select, func
from src.models.password_reset_otp import PasswordResetOTP


def _hash_token(raw_token: str) -> str:
    """SHA-256 hash of the raw refresh token for DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

def _is_phone_number(phone_number: str) -> bool:
    """Check if the phone number is a valid Egyptian phone number."""
    return bool(re.match(r"^01[0125][0-9]{8}$", phone_number))


def _is_valid_email(email: str) -> bool:
    """Check if the email is a valid email address."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.fullmatch(pattern, email))


def _is_strong_password(password: str) -> bool:
    password_regex = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$")
    return bool(password_regex.match(password))

def validate_password_strength(password: str) -> None:
    if not _is_strong_password(password):
        raise ValueError(
            "Password must be at least 8 characters long and include uppercase, lowercase, number, and special character."
        )
        


async def check_otp_rate_limit(user_id, db):

    window = datetime.utcnow() - timedelta(minutes=10)
    result = await db.execute(
        select(func.count())
        .select_from(PasswordResetOTP)
        .where(
            PasswordResetOTP.user_id == user_id,
            PasswordResetOTP.created_at >= window
        )
    )
    count = result.scalar()
    if count >= 3:
        raise HTTPException(
            status_code=429,
            detail="Too many OTP requests. Try again later."
        )