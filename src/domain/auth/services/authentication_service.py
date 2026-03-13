"""Authentication business logic — register, login, refresh, logout."""

import logging
from fastapi import HTTPException, status
from sqlalchemy import select
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import  create_access_token,  create_refresh_token
from src.core.security import  verify_password
from src.models.refresh_token import RefreshToken
from src.models.user import User, Profile 
from src.schemas.auth import TokenResponse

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
