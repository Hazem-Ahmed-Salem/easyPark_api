"""Pydantic schemas for user-related requests and responses."""

import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Schema for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=64)
    username: str | None = Field(None, min_length=3, max_length=50)
    first_name: str = Field(..., max_length=255)
    last_name: str = Field(..., max_length=255)
    # phone_number: str = Field(..., max_length=15,min_length=11)
    role: str = Field(..., max_length=255)
    
class AdminCreate(BaseModel):
    """Schema for admin registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=64)
    username: str | None = Field(None, min_length=3, max_length=50)
    first_name: str = Field(..., max_length=255)
    last_name: str = Field(..., max_length=255)
    phone_number: str = Field(..., max_length=15,min_length=11) 
    
class ForgetPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=8, max_length=64)

class UserRead(BaseModel):
    """Schema for returning user data (no sensitive fields)."""
    id: uuid.UUID
    email: str
    username: str | None
    is_active: bool
    is_verified: bool
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserRegisterRead(BaseModel):
    """Schema for returning user data (no sensitive fields)."""
    id: uuid.UUID
    model_config = {"from_attributes": True}