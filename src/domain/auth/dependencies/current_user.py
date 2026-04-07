import logging
import uuid
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from src.domain.redis.service import CacheService
from src.domain.redis.utils import user_key, version_key
from src.db.session import get_db
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.jwt import TokenError, decode_token
from src.models.user import User
from src.schemas.user import UserRead

logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()


async def get_current_user(
    token: str = Depends(http_bearer),
    db: AsyncSession = Depends(get_db),
) -> UserRead:

    try:
        payload = decode_token(token.credentials, expected_type="access")
    except TokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )

    user_id = str(uuid.UUID(payload["sub"]))
    key = user_key(user_id)
    token_version = int(payload["token_version"])
    current_version = await CacheService.get(version_key(user_id))
    current_version = int(current_version) if current_version else 0

    if token_version != current_version:
        raise HTTPException(
        status_code=401,
        detail="Session expired. Please log in again."
        )
    
    # 1️⃣ Try cache
    cached = await CacheService.get(key)

    if cached:
        user = UserRead(**cached)  # ✅ dict → Pydantic

    else:
        # 2️⃣ DB fallback
        result = await db.execute(select(User).where(User.id == user_id))
        db_user = result.scalar_one_or_none()

        if db_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # 3️⃣ Convert to Pydantic
        user = UserRead.model_validate(db_user)

        # 4️⃣ Cache it (as dict)
        await CacheService.set(
            key,
            user.model_dump(mode="json"),
            ttl=120
        )

    # 5️⃣ Business logic (always on Pydantic object)
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    return user
