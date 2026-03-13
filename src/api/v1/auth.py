"""Authentication API routes — v1."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.security import HTTPBearer
from src import db
from src.core.security import create_email_verification_otp
from src.db.session import get_db
from src.domain.auth.email_service import send_email_verification_email
from src.domain.auth.google_auth_service import verify_google_token
from src.models.email_verification import EmailVerifyOTP
from src.models.refresh_token import RefreshToken
from src.models.user import User
from src.core.jwt import generateJWT
from src.schemas.auth import  EmailVerificationOTPResponse, GenerateJWTResponse, LoginRequest, MessageResponse, RefreshRequest, TokenResponse, RegisterResponse, VerifyOTPRequest, VerifyOTPResponse
from src.schemas.google import GoogleResponse, GoogleUser,GoogleToken
from src.schemas.user import AdminCreate, ForgetPasswordRequest, ResetPasswordRequest, UserCreate, UserRead, UserRegisterRead
from src.domain.auth.services.authentication_service import authenticate_user
from src.domain.auth.services.registration_service import register_regular_user, register_admin_user
from src.domain.auth.services.token_service import refresh_tokens, logout
from src.domain.auth.services.password_reset_service import forget_password, reset_password, verify_password_reset_otp
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.auth.services.oauth_service import register_google_user 

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

http_bearer = HTTPBearer()


@router.post("/register", response_model=RegisterResponse, status_code=201)
async def register(data: UserCreate,background_tasks: BackgroundTasks,db: AsyncSession = Depends(get_db)):
    """Register a new user account."""
    user_id = await register_regular_user(data, db)
    if user_id:
        tokens:GenerateJWTResponse = generateJWT(user_id)
        otp: EmailVerificationOTPResponse = create_email_verification_otp(str(user_id))
        refresh_record = RefreshToken(
            jti=tokens.jti,
            token_hash=tokens.token_hash,
            user_id=user_id,
            expires_at=tokens.expires_at,
        )
        email_otp = EmailVerifyOTP(
            otp=otp.otp,
            expires_at=otp.expires_at,
            user_id=user_id,
        )
        db.add(refresh_record)
        db.add(email_otp)
        await db.commit()
        
        background_tasks.add_task(
            send_email_verification_email,
            email=data.email,
            otp=otp.otp
            )
        return RegisterResponse(
            message="User registered successfully",
            user=UserRegisterRead(id=str(user_id)),
            tokens=TokenResponse(
                access_token=tokens.access_token,
                refresh_token=tokens.refresh_token
                ),
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some error occurred after registration",
        )
        
        
# @router.post("/admin", response_model=RegisterResponse, status_code=201)
# async def register_admin(
#     data: AdminCreate,
#     current_user: User = Depends(get_current_user),
#     db: AsyncSession = Depends(get_db)
#     ):
#     """Register a new admin user."""
#     user_id = await register_admin_user(data, current_user, db)
#     if user_id:
#         tokens:TokenResponse = generateJWT(user_id)
#         return RegisterResponse(
#             message="User registered successfully",
#             user=UserRegisterRead(id=str(user_id)),
#             tokens=tokens,
#     )
#     else:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail="Some error occurred after registration",
#         )    
        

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


@router.post("/google", response_model=GoogleResponse, status_code=200)
async def google_login(token_id:GoogleToken, db: AsyncSession = Depends(get_db)):
    """Google OAuth login (to be implemented)."""
    google_user: GoogleUser = verify_google_token(token_id.token)
    user_id = await register_google_user(
        db=db,
        email=google_user.email,
        first_name=google_user.given_name,
        last_name=google_user.family_name,
        provider_account_id=google_user.google_id,
        is_verified= google_user.email_verified
    )
    if user_id:
        tokens:TokenResponse = generateJWT(user_id)
        return GoogleResponse(
            user_id=str(user_id),
            tokens=tokens,
    )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some error occurred after registration",
        )


@router.post("/forget-password", status_code=200, response_model=MessageResponse)
async def request_forget_password(data: ForgetPasswordRequest, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    return MessageResponse(message=await forget_password(data, background_tasks, db))

@router.post("/verify-otp", status_code=200, response_model=VerifyOTPResponse)
async def request_verify_otp(data: VerifyOTPRequest, db: AsyncSession = Depends(get_db)):
    token = await verify_password_reset_otp(data, db)
    return VerifyOTPResponse(token=token)


@router.post("/reset-password", status_code=200,response_model=MessageResponse)
async def request_reset_password(
    data: ResetPasswordRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(http_bearer)
):
    user_email:str = await reset_password(data,token ,background_tasks, db)
    
    return MessageResponse(message=f"Password has been successfully reset for user: {user_email}")


# async def request_email_verify_otp(
#     current_user: User = Depends(get_current_user),
#     background_tasks: BackgroundTasks = Depends(),
#     db: AsyncSession = Depends(get_db)
# ):
#     otp: EmailVerificationOTPResponse = create_email_verification_otp(str(current_user.id))
#     email_otp = EmailVerifyOTP(
#         otp=otp.otp,
#         expires_at=otp.expires_at,
#         user_id=current_user.id,
#     )
#     db.add(email_otp)
#     await db.commit()
    
#     background_tasks.add_task(
#         send_email_verification_email,
#         email=current_user.email,
#         otp=otp.otp
#         )
    
#     return MessageResponse(message="Email verification OTP sent successfully")