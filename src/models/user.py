"""SQLAlchemy model for the users table."""

import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel,Relationship,DateTime, func


class UserRole(str, Enum):
    DRIVER = "driver"
    GARAGE_OWNER = "garage_owner"
    VALET = "valet"
    ADMIN = "admin"

class User(SQLModel, table=True):
    __tablename__ = "users"

    id:uuid.UUID = Field(default_factory=uuid.uuid4,index=True, primary_key=True,nullable=False)

    national_id: str | None = Field(default=None, min_length=14,max_length=14,index=True, unique=True, nullable=True)

    email: str  = Field(max_length=255,index=True, unique=True, nullable=False) 

    hashed_password: str = Field(nullable=False)

    username: str | None = Field(default=None, max_length=255, index=True, unique=True, nullable=True)

    is_active: bool = Field(default=True)

    is_verified: bool = Field(default=False)

    role: UserRole = Field(default=UserRole.DRIVER, nullable=False)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=False)
    
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    refresh_tokens: list["RefreshToken"] = Relationship(
        back_populates="user",
        cascade_delete= True
    )

    profile: "Profile" = Relationship(
        back_populates="user",
        cascade_delete= True
    )

    # password: "Password" = Relationship(
    #     back_populates="user",
    #     cascade_delete= True
    # )

    def __repr__(self) -> str:
        return f"<User {self.email}>"



# class Password(SQLModel, table=True):
#     __tablename__ = "passwords"

#     user_id:uuid.UUID = Field(index=True,primary_key=True,foreign_key="users.id",nullable=False)


#     created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=False)
    
#     updated_at: datetime = Field(default_factory=func.now(), nullable=False)

#     user: User = Relationship(back_populates="hashed_password")


class Profile(SQLModel, table=True):
    __tablename__ = "profiles"

    id:uuid.UUID = Field(default_factory=uuid.uuid4,primary_key=True,nullable=False)

    user_id:uuid.UUID = Field(unique=True,index=True,foreign_key="users.id",nullable=False)

    first_name: str = Field(max_length=255,nullable=False)

    last_name: str = Field(max_length=255,nullable=False)

    profile_picture: str | None = Field(default=None, nullable=True)

    phone_number: str = Field(nullable=False, min_length=11, max_length=15,unique=True)

    address: str | None = Field(default=None, nullable=True)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=False)
    
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    user: User = Relationship(back_populates="profile")

    def __repr__(self) -> str:
        return f"<Profile {self.user_id}>"