import logging
import uuid
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from src.db.session import get_db
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import TokenError, decode_token

from src.models.user import User

logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()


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

