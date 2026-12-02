"""Authentication API routes — v1."""

import datetime

from fastapi import APIRouter, Depends, HTTPException, Request,status
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.security import HTTPBearer
from src.db.session import get_db
from src.domain.auth.email_service import send_email_verification_email, send_email_verification_success_email, send_password_change_email
from src.domain.auth.google_auth_service import verify_google_token
from src.models.user import User
from src.core.jwt import generateJWT
from src.core.rate_limiting import rate_limit
from src.schemas.auth import  (
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    TokenResponse,
    RegisterResponse,
    VerifyEmailVerificationOTPRequest,
    VerifyPasswordResetOTPRequest,
    VerifyOTPResponse
    )
from src.schemas.google import GoogleResponse, GoogleUser,GoogleToken
from src.schemas.user import AdminCreate, ForgetPasswordRequest, ResetPasswordRequest, UserCreate, UserRead
from src.domain.auth.services.authentication_service import authenticate_user, verify_email_verification_otp,request_email_verification_otp
from src.domain.auth.services.registration_service import register_regular_user,register_admin_user
from src.domain.auth.services.token_service import refresh_tokens, logout
from src.domain.auth.services.password_reset_service import change_password, forget_password, reset_password, verify_password_reset_otp
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.auth.services.oauth_service import register_google_user 

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

http_bearer = HTTPBearer()


@router.post("/register", response_model=RegisterResponse, status_code=201)
async def register(data: UserCreate,background_tasks: BackgroundTasks,db: AsyncSession = Depends(get_db)):
    """Register a new user account."""
    response:RegisterResponse = await register_regular_user(data,db,background_tasks)
    return response
        
        
@router.post("/register/admin", response_model=RegisterResponse, status_code=201)
async def register_admin(
    data: AdminCreate,
    background_tasks:BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
    ):
    """Register a new admin user."""
    response:RegisterResponse = await register_admin_user(data,current_user,db,background_tasks)
    return response
                

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate and receive access + refresh tokens."""
    return await authenticate_user(data.email, data.password, db)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Exchange a valid refresh token for a new token pair."""
    return await refresh_tokens(data.refresh_token, db)


@router.post("/logout", response_model=MessageResponse)
async def logout_route(
    data: RefreshRequest,
    _current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke the given refresh token (requires authentication)."""
    await logout(data.refresh_token, db)
    return MessageResponse(message="Successfully logged out")


@router.get("/me", response_model=UserRead)
async def me(current_user:User = Depends(get_current_user)):
    """Get the currently authenticated user's profile."""
    return current_user


@router.post("/google", response_model=TokenResponse, status_code=200)
async def google_login(token_id:GoogleToken, db: AsyncSession = Depends(get_db)):
    """Google OAuth login (to be implemented)."""
    google_user: GoogleUser = verify_google_token(token_id.token)
    user_id = await register_google_user(
        db=db,
        email=google_user.email,
        first_name=google_user.given_name,
        last_name=google_user.family_name,
        provider_account_id=google_user.google_id,
        is_verified= google_user.email_verified,
        phone_number=token_id.phone_number,
        photo=google_user.picture,
        role=token_id.role
    )
    if user_id:
        tokens:TokenResponse = await generateJWT(user_id)
        return tokens
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some error occurred after registration",
        )

@router.put("/password-change", status_code=200, response_model=MessageResponse)
async def password_change_endpoint(
    current_password: str,
    new_password: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    is_changed = await change_password(
        user=current_user,
        current_password=current_password,
        new_password=new_password,
        db=db
    )
    if not is_changed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Something went wrong, password hasn't been changed",
        )
    background_tasks.add_task(
        send_password_change_email,
        email=current_user.email,
        update_at=datetime.datetime.now()
    )
    
    return MessageResponse(message="Password has been successfully changed")


@router.post("/password-reset/request", status_code=200, response_model=MessageResponse)
async def password_reset_request_endpoint(data: ForgetPasswordRequest, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    return MessageResponse(message=await forget_password(data,background_tasks ,db))


@router.post("/password-reset/verify", status_code=200, response_model=VerifyOTPResponse)
async def password_reset_verify_endpoint(data: VerifyPasswordResetOTPRequest, db: AsyncSession = Depends(get_db)):
    token = await verify_password_reset_otp(data, db)
    return VerifyOTPResponse(token=token)


@router.post("/password-reset/confirm", status_code=200,response_model=MessageResponse)
async def password_reset_confirm_endpoint(
    data: ResetPasswordRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(http_bearer)
):
    is_password_reseted:bool= await reset_password(data,token ,background_tasks, db)
    if is_password_reseted:
        return MessageResponse(message="Password has been successfully reset")
    else:
        return MessageResponse(message="Password hasn't been reseted something went wrong ")


@router.post("/email-verification/request",status_code=200,response_model=MessageResponse)
@rate_limit(limit=3, window=60)
async def email_verification_request_endpoint(
    request:Request,
    background_tasks: BackgroundTasks,
    current_user: UserRead = Depends(get_current_user),
):

    if current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already verified",
        )
    
    otp: str = await request_email_verification_otp(current_user)
    # Send email after transaction
    background_tasks.add_task(
        send_email_verification_email,
        email=current_user.email,
        otp=otp,
    )
    print(f"OTP for user {current_user.email}: {otp}")  # For debugging, remove in production
    print(f"Email verification OTP requested for user {current_user.email}")  # For debugging, remove in production
    return MessageResponse(
        message="Email verification OTP has been sent to your email address"
    )


@router.post("/email-verification/verify", status_code=200, response_model=MessageResponse)
@rate_limit(limit=3, window=60)
async def email_verification_verify_endpoint(
    request:Request,
    data: VerifyEmailVerificationOTPRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.is_verified:
        raise HTTPException(400, "Email already verified")

    verified = await verify_email_verification_otp(data, current_user, db)

    if not verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP",
        )

    background_tasks.add_task(
        send_email_verification_success_email,
        email=current_user.email,
    )

    return MessageResponse(message="Email successfully verified")


