"""Pydantic schemas for user-related requests and responses."""

import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Schema for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=64)
    username: str | None = Field(None, min_length=3, max_length=50)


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

