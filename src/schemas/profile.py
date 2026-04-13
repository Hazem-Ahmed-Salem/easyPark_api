import datetime

from pydantic import BaseModel, EmailStr, Field
from src.models.user import UserRole

class ProfileResponse(BaseModel):
    """Schema for user profile response."""
    id: str
    user_id: str
    email: EmailStr
    first_name: str
    last_name: str
    full_name: str | None = None
    profile_picture: str | None = None
    role: UserRole
    is_active: bool
    is_verified: bool
    provider: str | None = None
    created_at: datetime.datetime
    updated_at: datetime.datetime