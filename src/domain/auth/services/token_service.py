"""Authentication business logic — register, login, refresh, logout."""

import logging
from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy import select, update
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import TokenError, create_access_token,  create_refresh_token, decode_token
from src.models.refresh_token import RefreshToken
from src.schemas.auth import TokenResponse
from src.domain.auth.utils import _hash_token


logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()

# ── Service Functions ───────────────────────────────────────────
    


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
    new_access = await create_access_token(user_id)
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

