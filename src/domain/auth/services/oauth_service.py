"""Authentication business logic — register, login, refresh, logout."""

import logging
import uuid
from src.domain.auth.services.registration_service import create_profile, create_user
from src.models.user import OAuthAccount, UserRole
from src.domain.wallet.services import create_wallet_for_user
from sqlalchemy import select
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User


logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()

# ── Service Functions ───────────────────────────────────────────





async def create_oauth_account(user_id: uuid.UUID, provider: str, provider_account_id: str, db: AsyncSession) -> None:
    oauth_account = OAuthAccount(
        user_id=user_id,
        provider=provider,
        provider_account_id=provider_account_id,
    )
    db.add(oauth_account)
    
    
async def register_google_user(
    db: AsyncSession,
    email: str,
    first_name: str | None,
    last_name: str | None,
    provider_account_id: str,
    phone_number:str,
    role:str,
    is_verified: bool | None,
    photo:str | None = None,
) -> uuid.UUID:
    query = select(User).where(User.email == email) 
    result = await db.execute(query)
    existing_user = result.scalar_one_or_none()
    if existing_user:
        return existing_user.id
    else:
        user = await create_user(
            db=db,
            email=email,
            username=email.split("@")[0],
            role=UserRole(role),
            is_verified=is_verified
        )

        await create_profile(
            db=db,
            user_id=user.id,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            photo=photo,
        )
        await create_oauth_account(
            user_id=user.id,
            provider="google",
            provider_account_id=provider_account_id,
            db=db   
        )
        await create_wallet_for_user(db, user.id)

        await db.commit()

        return user.id

