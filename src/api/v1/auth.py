"""Authentication API routes — v1."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.session import get_db
from src.models.user import User
from src.core.jwt import generateJWT
from src.schemas.auth import LoginRequest, MessageResponse, RefreshRequest, TokenResponse, RegisterResponse
from src.schemas.user import AdminCreate, UserCreate, UserRead, UserRegisterRead
from src.domain.auth.services import (
    authenticate_user,
    get_current_user,
    logout,
    refresh_tokens,
    register_admin_user,
    register_user,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])



@router.post("/register", response_model=RegisterResponse, status_code=201)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Register a new user account."""
    user_id = await register_user(data, db)
    if user_id:
        tokens:TokenResponse = generateJWT(user_id)
        return RegisterResponse(
            message="User registered successfully",
            user=UserRegisterRead(id=str(user_id)),
            tokens=tokens,
    )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some error occurred after registration",
        )
        
        
@router.post("/admin", response_model=RegisterResponse, status_code=201)
async def register_admin(
    data: AdminCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
    ):
    """Register a new admin user."""
    user_id = await register_admin_user(data, current_user, db)
    if user_id:
        tokens:TokenResponse = generateJWT(user_id)
        return RegisterResponse(
            message="User registered successfully",
            user=UserRegisterRead(id=str(user_id)),
            tokens=tokens,
    )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some error occurred after registration",
        )    
        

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

