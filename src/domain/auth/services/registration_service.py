import logging
import uuid
from fastapi import BackgroundTasks, HTTPException
from src.core.jwt import generateJWT
from src.domain.auth.dependencies import current_user
from src.domain.auth.email_service import send_email_verification_email
from src.domain.auth.error import handle_integrity_error
from src.domain.auth.services.authentication_service import request_email_verification_otp
from src.domain.wallet.services import create_wallet_for_user
from src.models.refresh_token import RefreshToken
from src.models.user import  UserRole
from pydantic import EmailStr
from sqlalchemy.exc import IntegrityError
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.models.user import User, Profile , Password
from src.schemas.auth import EmailVerificationOTPResponse, GenerateJWTResponse, RegisterResponse, TokenResponse
from src.schemas.user import AdminCreate, UserCreate
from src.core.security import create_email_verification_otp, hash
from src.domain.auth.utils import  _hash_token, validate_password_strength


logger = logging.getLogger(__name__)
http_bearer = HTTPBearer()



async def create_user(
    db: AsyncSession,
    email: EmailStr,
    username: str | None,
    role: UserRole,
    is_verified: bool | None = None,
) -> User:
    try:
        user = User(
            email=email.lower(),
            username=username.strip().lower() if username else None,
            role=role,
            is_verified=is_verified
        )

        db.add(user)
        await db.flush()
    except IntegrityError as e:
        await db.rollback()
        raise handle_integrity_error(e)

    return user

async def create_password(
    db: AsyncSession,
    user_id: uuid.UUID,
    password: str,
) -> None:

    validate_password_strength(password)

    hashed_password = hash(password)

    password_obj = Password(
        user_id=user_id,
        hashed_password=hashed_password,
    )

    db.add(password_obj)

async def create_profile(
    db: AsyncSession,
    user_id: uuid.UUID,
    first_name: str | None,
    last_name: str | None,
    phone_number: str | None = None,
    photo: str | None =None
) -> Profile:

    # 1. Check if user already has a profile
    result = await db.execute(
        select(Profile).where(Profile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()

    # 2. If phone is provided → check uniqueness
    if phone_number:
        result = await db.execute(
            select(Profile).where(Profile.phone_number == phone_number)
        )
        existing_phone = result.scalar_one_or_none()

        if existing_phone and (not profile or existing_phone.id != profile.id):
            raise HTTPException(status_code=400, detail="Phone number already in use")

    if profile:
        # UPDATE
        if first_name:
            profile.first_name = first_name.strip().lower()
        if last_name:
            profile.last_name = last_name.strip().lower()
        if phone_number:
            profile.phone_number = phone_number
        if photo:
            profile.profile_picture = photo

    else:
        # CREATE
        profile = Profile(
            user_id=user_id,
            first_name=first_name.strip().lower() if first_name else None,
            last_name=last_name.strip().lower() if last_name else None,
            phone_number=phone_number,
            profile_picture = photo
        )
        db.add(profile)

    return profile


async def register_regular_user(
    data: UserCreate,
    db: AsyncSession,
    background_tasks: BackgroundTasks,
) -> RegisterResponse:

    try:
        if UserRole(data.role) == UserRole.ADMIN:
            raise ValueError("Cannot register as admin")

        async with db.begin():  

            # 1️⃣ Create user
            user = await create_user(
                db=db,
                email=data.email,
                username=data.username,
                role=UserRole(data.role),
            )

            # 2️⃣ Create password
            await create_password(
                db=db,
                user_id=user.id,
                password=data.password,
            )

            # 3️⃣ Create profile
            await create_profile(
                db=db,
                user_id=user.id,
                first_name=data.first_name,
                last_name=data.last_name,
                phone_number=data.phone_number,
            )
            await create_wallet_for_user(db, user.id)
            # 4️⃣ Generate JWT refresh token
            tokens: GenerateJWTResponse = await generateJWT(user.id)

            refresh_record = RefreshToken(
                jti=tokens.jti,
                token_hash=tokens.token_hash,
                user_id=user.id,
                expires_at=tokens.expires_at,
            )
            
            # 5️⃣ Generate email verification OTP and send email
            otp: str = await request_email_verification_otp(user)
            background_tasks.add_task(
                send_email_verification_email,
                email=user.email,
                otp=otp,
            )
            

            # 6️⃣ Save records
            db.add(refresh_record)

        # 🔓 Transaction commits automatically here

        return RegisterResponse(
            message="User registered successfully",
            tokens=TokenResponse(
                access_token=tokens.access_token,
                refresh_token=tokens.refresh_token,
            ),
        )

    except IntegrityError as e:
        raise handle_integrity_error(e)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    

async def register_admin_user(data: AdminCreate, user: User, db: AsyncSession, background_tasks: BackgroundTasks) -> RegisterResponse:
    """
    Create a new ADMIN user.
    """

    try:
        if user.role != UserRole.ADMIN:
            raise ValueError("Only admins can register new admin users")

          # 🔒 Start transaction

        #1️⃣ Create user
        new_user = await create_user(
                db=db,
                email=data.email,
                username=data.username,
                role=UserRole.ADMIN,
            )

        # 2️⃣ Create password
        await create_password(
                db=db,
                user_id=new_user.id,
                password=data.password,
            )

        # 3️⃣ Create profile
        await create_profile(
                db=db,
                user_id=new_user.id,
                first_name=data.first_name,
                last_name=data.last_name,
                phone_number=data.phone_number,
            )
        await create_wallet_for_user(db, new_user.id)

        # 4️⃣ Generate JWT refresh token
        tokens: GenerateJWTResponse = await generateJWT(new_user.id)

        refresh_record = RefreshToken(
                jti=tokens.jti,
                token_hash=tokens.token_hash,
                user_id=new_user.id,
                expires_at=tokens.expires_at,
            )


        otp: str = await request_email_verification_otp(new_user)
        background_tasks.add_task(
                send_email_verification_email,
                email=new_user.email,
                otp=otp,
            )

        # 6️⃣ Save records
        db.add(refresh_record)
        await db.commit()


        logger.info("New admin registered: %s", new_user.email)

        return RegisterResponse(
            message="Admin user registered successfully",
            tokens=TokenResponse(
                access_token=tokens.access_token,
                refresh_token=tokens.refresh_token,
            ),
        )

    except IntegrityError as e:
        raise handle_integrity_error(e)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
