"""JWT access / refresh token creation and validation."""

import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from src.domain.auth.utils import _hash_token
from src.domain.redis.service import CacheService
from src.schemas.auth import  GenerateJWTResponse, TokenResponse
from src.core.config import settings
from src.domain.redis.utils import version_key
class TokenError(Exception):
    """Raised when a token is invalid, expired, or has the wrong type."""



async def create_access_token(user_id: str,) -> str:
    """
    Create an access token.
    """
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    version = await CacheService.get(version_key(user_id))
    version = int(version) if version else 0
    payload = {
        "sub": user_id,
        "type": "access",
        "token_version": version,
        "iat": now,
        "exp": expire,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    return token

def create_refresh_token(user_id: str) -> tuple[str, str, datetime]:
    """
    Create a refresh token.
    """
    expires_delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    payload = {
        "sub": user_id,
        "jti":jti,
        "type": "refresh",
        "iat": now,
        "exp": expire,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, jti, expire

async def generateJWT(user_id: uuid.UUID) -> GenerateJWTResponse:
    user_id_str = str(user_id)
    access_token = await create_access_token(user_id_str)
    refresh_token, jti, expire = create_refresh_token(user_id_str)
    return GenerateJWTResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=user_id_str,
        token_hash=_hash_token(refresh_token),
        jti=jti,
        expires_at=expire,
    )


def decode_token(token: str, *, expected_type: str = "access") -> dict:
    """Decode and validate a JWT.

    Raises:
        TokenError: on any validation failure (signature, expiry, type).
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except JWTError as exc:
        raise TokenError(f"Invalid token: {exc}") 

    if payload.get("type") != expected_type:
        raise TokenError(f"Expected token type '{expected_type}', got '{payload.get('type')}'")

    return payload


def create_password_reset_token(user_id: str,email:str) -> tuple[str, datetime]:
    """
    Create a password reset token.
    """
    expires_delta = timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    payload = {
        "sub": user_id,
        "email":email,
        "type": "password_reset",
        "iat": now,
        "exp": expire,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expire


def create_email_verification_token(user_id: str) -> tuple[str, datetime]:
    """
    Create an email verification token.
    """
    expires_delta = timedelta(hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS)
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    payload = {
        "sub": user_id,
        "type": "email_verification",
        "iat": now,
        "exp": expire,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expire