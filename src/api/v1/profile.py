from fastapi import APIRouter, Depends, HTTPException, Request,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from src.db.session import get_db
from src.models.user import User, UserRole, Profile
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.profile.services import fetch_profile

router = APIRouter(prefix="/api/v1/profile", tags=["profile"])


@router.get("/me")
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await fetch_profile(current_user, db)

## TODO: Add update endpoint for profile
## TODO: Add delete endpoint for profile