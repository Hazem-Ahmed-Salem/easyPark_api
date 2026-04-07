"""Pydantic schemas for authentication requests and responses."""

import datetime

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Schema for the login endpoint."""
    email: str
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """Schema for token pair returned on login / refresh."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    
class GenerateJWTResponse(BaseModel):
    """Schema for token pair returned on login / refresh."""
    access_token: str
    refresh_token: str
    user_id: str
    token_hash: str
    jti: str
    expires_at: datetime.datetime
    

class PasswordResetOTPResponse(BaseModel):
    """Schema for password reset response."""
    otp: str
    expires_at: datetime.datetime
    otp_type: str = "password_reset_otp"

class EmailVerificationOTPResponse(BaseModel):
    """Schema for email verification response."""
    otp: str
    expires_at: datetime.datetime
    otp_type: str = "email_verification_otp"

class VerifyPasswordResetOTPRequest(BaseModel):
    """Schema for OTP verification."""
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)

class VerifyEmailVerificationOTPRequest(BaseModel):
    """Schema for OTP verification."""
    otp: str = Field(..., min_length=6, max_length=6)


class RefreshRequest(BaseModel):
    """Schema for the refresh endpoint."""
    refresh_token: str


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str

class RegisterResponse(BaseModel):
    """Schema for user registration response."""
    message: str = "User registered successfully"
    tokens: TokenResponse
    
class VerifyOTPResponse(BaseModel):
    """Schema for email verification."""
    message: str = "OTP verified successfully"
    token: str
    token_type: str = "PasswordReset"

