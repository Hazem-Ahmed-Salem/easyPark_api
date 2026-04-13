from fastapi import  HTTPException, Request,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select,delete, update
from sqlalchemy.orm import selectinload, outerjoin
from src.domain.profile.utils import to_profile_response
from src.models.user import User, Profile,OAuthAccount



async def fetch_profile(
    current_user: User ,
    db: AsyncSession 
):
    result = await db.execute(
        select(Profile, OAuthAccount)
        .outerjoin(OAuthAccount, OAuthAccount.user_id == Profile.user_id)
        .where(Profile.user_id == current_user.id)
    )

    row = result.first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    else:
        profile, oauth_account = row
        return await to_profile_response(
            current_user,
            profile,
            oauth_account
        )