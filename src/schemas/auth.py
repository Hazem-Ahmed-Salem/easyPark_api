"""Pydantic schemas for authentication requests and responses."""

import datetime

from pydantic import BaseModel, EmailStr, Field
from src.schemas.user import UserRead, UserRegisterRead

class LoginRequest(BaseModel):
    """Schema for the login endpoint."""
    email: str
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """Schema for token pair returned on login / refresh."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    

class PasswordResetOTPResponse(BaseModel):
    """Schema for password reset response."""
    otp: str
    expires_at: datetime.datetime
    otp_type: str = "PasswordResetOTP"





class RefreshRequest(BaseModel):
    """Schema for the refresh endpoint."""
    refresh_token: str


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str

class RegisterResponse(BaseModel):
    """Schema for user registration response."""
    message: str = "User registered successfully"
    user: UserRegisterRead
    tokens: TokenResponse
    
