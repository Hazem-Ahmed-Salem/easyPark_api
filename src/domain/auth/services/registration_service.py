import logging
import uuid
from fastapi import BackgroundTasks, HTTPException
from src.core.jwt import generateJWT
from src.domain.auth.email_service import send_email_verification_email
from src.domain.auth.error import handle_integrity_error
from src.models.email_verification import EmailVerifyOTP
from src.models.refresh_token import RefreshToken
from src.models.user import  UserRole
from pydantic import EmailStr
from sqlalchemy.exc import IntegrityError
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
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
    first_name: str | None ,
    last_name: str | None,
    phone_number: str | None = None,
) -> None:

    profile = Profile(
        user_id=user_id,
        first_name=first_name.strip().lower() if first_name else None,
        last_name=last_name.strip().lower() if last_name else None,
        phone_number=phone_number,
    )

    db.add(profile)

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
            )

            # 4️⃣ Generate JWT refresh token
            tokens: GenerateJWTResponse = generateJWT(user.id)

            refresh_record = RefreshToken(
                jti=tokens.jti,
                token_hash=tokens.token_hash,
                user_id=user.id,
                expires_at=tokens.expires_at,
            )

            # 5️⃣ Generate email verification OTP
            otp: EmailVerificationOTPResponse = create_email_verification_otp(str(user.id))

            email_otp = EmailVerifyOTP(
                otp_hash=_hash_token(otp.otp),
                expires_at=otp.expires_at,
                user_id=user.id,
            )

            # 6️⃣ Save records
            db.add_all([refresh_record, email_otp])

        # 🔓 Transaction commits automatically here

        # 7️⃣ Send email AFTER commit
        background_tasks.add_task(
            send_email_verification_email,
            email=data.email,
            otp=otp.otp,
        )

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

        # 4️⃣ Generate JWT refresh token
        tokens: GenerateJWTResponse = generateJWT(new_user.id)

        refresh_record = RefreshToken(
                jti=tokens.jti,
                token_hash=tokens.token_hash,
                user_id=new_user.id,
                expires_at=tokens.expires_at,
            )

        # 5️⃣ Generate email verification OTP
        otp: EmailVerificationOTPResponse = create_email_verification_otp(str(new_user.id))

        email_otp = EmailVerifyOTP(
                otp_hash=_hash_token(otp.otp),
                expires_at=otp.expires_at,
                user_id=new_user.id,
            )

        # 6️⃣ Save records
        db.add_all([refresh_record, email_otp])
        await db.commit()

        # 7️⃣ Send email AFTER commit
        background_tasks.add_task(
            send_email_verification_email,
            email=data.email,
            otp=otp.otp,
        )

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
