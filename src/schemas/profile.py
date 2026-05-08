import datetime

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from src.models.user import UserRole
from fastapi import Form
from src.schemas.wallet import WalletInfo



class ProfileResponse(BaseModel):
    id: str
    user_id: str
    email: EmailStr
    username:str
    national_id:str | None
    phone_number:str | None
    first_name: str
    last_name: str
    full_name: str | None = None
    profile_picture: str | None = None
    role: UserRole
    is_active: bool
    is_verified: bool
    provider: str | None = None

    wallet: WalletInfo | None = None

    created_at: datetime.datetime
    updated_at: datetime.datetime
    


class ProfileUpdateRequest:
    def __init__(
        self,
        first_name:   Optional[str] = Form(None),
        last_name:    Optional[str] = Form(None),
        phone_number: Optional[str] = Form(None),
        username:     Optional[str] = Form(None),
        national_id:  Optional[str] = Form(None),
    ):
        self.first_name = first_name
        self.last_name = last_name
        self.phone_number = phone_number
        self.username = username
        self.national_id = national_id