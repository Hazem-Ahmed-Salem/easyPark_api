from fastapi import  HTTPException, Request,status,Query,UploadFile  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select,delete, update
from sqlalchemy.orm import selectinload, outerjoin
from src.domain.profile.utils import is_valid_profile_update, to_profile_response
from src.domain.wallet.services import get_wallet_by_user
from src.models.user import User, Profile,OAuthAccount
from src.models.wallet import Wallet
from src.schemas.profile import ProfileUpdateRequest
from src.domain.profile.utils import save_profile_picture


async def fetch_profile(
    current_user: User,
    db: AsyncSession
):
    result = await db.execute(
        select(Profile, OAuthAccount, Wallet)
        .outerjoin(OAuthAccount, OAuthAccount.user_id == Profile.user_id)
        .outerjoin(Wallet, Wallet.user_id == Profile.user_id)
        .where(Profile.user_id == current_user.id)
    )

    row = result.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )

    profile, oauth_account, wallet = row

    return await to_profile_response(
        current_user,
        profile,
        wallet,
        oauth_account
    )
        
async def update_existing_profile(
    current_user: User,
    data: ProfileUpdateRequest,
    file: UploadFile | None,
    db: AsyncSession
):
    result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )

    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    if not is_valid_profile_update(data):
        raise HTTPException(status_code=400, detail="Invalid profile update data")

    # 🔥 Handle file upload
    if file:
        photo_url = await save_profile_picture(file)
        profile.profile_picture = photo_url

    # 🔄 Manual PATCH update (since no Pydantic model here)
    if data.first_name is not None:
        profile.first_name = data.first_name

    if data.last_name is not None:
        profile.last_name = data.last_name

    if data.phone_number is not None:
        profile.phone_number = data.phone_number

    update_values = {}

    if data.username is not None:
        update_values["username"] = data.username

    if data.national_id is not None:
        update_values["national_id"] = data.national_id

    db.add(profile)

    if update_values:
        await db.execute(
            update(User)
            .where(User.id == current_user.id)
            .values(**update_values)
        )

    await db.commit()

    await db.refresh(profile)

    result_user = await db.execute(
        select(User).where(User.id == current_user.id)
    )

    updated_user = result_user.scalar_one()

    return await to_profile_response(
        updated_user,
        profile,
        None,
        None
    )