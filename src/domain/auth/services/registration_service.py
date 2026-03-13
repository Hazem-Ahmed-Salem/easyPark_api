import logging
import uuid
from fastapi import HTTPException
from src.domain.auth.error import handle_integrity_error
from src.models.user import  UserRole
from pydantic import EmailStr
from sqlalchemy.exc import IntegrityError
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.user import User, Profile , Password
from src.schemas.user import AdminCreate, UserCreate
from src.core.security import hash
from src.domain.auth.utils import  validate_password_strength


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
        if role == UserRole.ADMIN:
            raise ValueError("Cannot register as admin")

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

async def register_regular_user(data: UserCreate, db: AsyncSession):

    try:
        user = await create_user(
            db=db,
            email=data.email,
            username=data.username,
            role=UserRole(data.role),
        )

        await create_password(
            db=db,
            user_id=user.id,
            password=data.password,
        )

        await create_profile(
            db=db,
            user_id=user.id,
            first_name=data.first_name,
            last_name=data.last_name,
        )

        await db.commit()
        await db.refresh(user)

    except IntegrityError as e:
        await db.rollback()
        raise handle_integrity_error(e)
    except ValueError as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

    return user.id

async def register_admin_user(data: AdminCreate,user: User, db: AsyncSession):
    """
    Create a new ADMIN user.
    """

    try:
        if user.role is not UserRole.ADMIN:
            raise ValueError("Only admins can register new admin users")
        
        user = await create_user(
            db=db,
            email=data.email,
            username=data.username,
            role=UserRole.ADMIN,
        )
        await create_password(
            db=db,
            user_id=user.id,
            password=data.password,
        )

        await create_profile(
            db=db,
            user_id=user.id,
            first_name=data.first_name,
            last_name=data.last_name,
            phone_number=data.phone_number,
        )

        await db.commit()
        await db.refresh(user)

    except IntegrityError as e:
        await db.rollback()
        raise handle_integrity_error(e)
    
    logger.info("New admin registered: %s", user.email)

    return user.id
