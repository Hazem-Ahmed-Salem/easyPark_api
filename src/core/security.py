import bcrypt
from fastapi.security import OAuth2PasswordBearer
from src.core.config import settings
from src.core import jwt
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import decode_token
from src.models.email_verification import EmailVerifyOTP
from src.schemas.auth import EmailVerificationOTPResponse, PasswordResetOTPResponse
import secrets

oauth2_password_bearer = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def hash(password: str) -> str:
    """Hash a plaintext with bcrypt + random salt."""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    pwd_bytes = password.encode("utf-8")
    hashed_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(pwd_bytes, hashed_bytes)

# def verify_password_reset_token(token: str) -> dict:
#     """Decode and validate a password reset token."""
#     return decode_token(token, expected_type="password_reset")

def create_password_reset_otp(user_id: str):
    """Create a password reset OTP for the given user."""
    # Generate a random 6-digit OTP
    otp = str(secrets.randbelow(1000000)).zfill(6)
    expires_at = jwt.datetime.now(jwt.timezone.utc) + jwt.timedelta(minutes=settings.PASSWORD_RESET_OTP_EXPIRE_MINUTES)
    return PasswordResetOTPResponse(
        otp=otp,
        expires_at=expires_at,
    )

def create_email_verification_otp(user_id: str):
    """Create an email verification OTP for the given user."""
    otp = str(secrets.randbelow(1000000)).zfill(6)
    expires_at = jwt.datetime.now(jwt.timezone.utc) + jwt.timedelta(minutes=settings.EMAIL_OTP_EXPIRY_MINUTES)
    return EmailVerificationOTPResponse(
        otp=otp,
        expires_at=expires_at,
    )