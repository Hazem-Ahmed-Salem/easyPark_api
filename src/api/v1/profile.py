from fastapi import UploadFile, File, Depends
from fastapi import APIRouter #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.session import get_db
from src.models.user import User, UserRole, Profile
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.profile.services import fetch_profile, update_existing_profile
from src.schemas.profile import ProfileUpdateRequest

router = APIRouter(prefix="/api/v1/profile", tags=["profile"])


@router.get("/me")
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await fetch_profile(current_user, db)



@router.patch("/me")
async def update_profile(
    data: ProfileUpdateRequest = Depends(),
    profile_image: UploadFile | None = File(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await update_existing_profile(current_user, data, profile_image, db)

## TODO: Add delete endpoint for profile