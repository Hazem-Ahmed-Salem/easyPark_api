import datetime
from pydantic import BaseModel, EmailStr, Field
from src.schemas.auth import TokenResponse

class GoogleResponse(BaseModel):
    """Schema for user registration response."""
    user_id: str
    tokens: TokenResponse
    
class GoogleToken(BaseModel):
    """Schema for Google OAuth token exchange."""
    token: str
    role:str
    phone_number: str

class GoogleUser(BaseModel):
    """Schema for user info returned by Google."""
    google_id: str
    email: str
    name: str | None
    picture: str | None
    given_name: str | None
    family_name: str | None
    email_verified: bool | None