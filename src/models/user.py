"""SQLAlchemy model for the users table."""

import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel,Relationship,DateTime
from sqlalchemy import Column


class UserRole(str, Enum):
    DRIVER = "driver"
    GARAGE_OWNER = "garage_owner"
    VALET = "valet"
    ADMIN = "admin"

class User(SQLModel, table=True):
    __tablename__ = "users"

    id: uuid.UUID = Field(
    default_factory=uuid.uuid4,
    primary_key=True,
    index=True,
    nullable=False
)
    national_id: str | None = Field(default=None, min_length=14,max_length=14,index=True, unique=True, nullable=True)

    email: str  = Field(max_length=255,index=True, unique=True, nullable=False) 

    username: str | None = Field(default=None, max_length=255, index=True, unique=True, nullable=True)

    is_active: bool = Field(default=True)

    is_verified: bool = Field(default=False)

    role: UserRole = Field(default=UserRole.DRIVER, nullable=False)

    created_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    updated_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(
        DateTime(timezone=True),
        nullable=False,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

    # Relationships
    refresh_tokens: list["RefreshToken"] = Relationship(
        back_populates="user",
        cascade_delete= True
    )

    profile: "Profile" = Relationship(
        back_populates="user",
        cascade_delete= True
    )

    password: "Password" = Relationship(
        back_populates="user",
        cascade_delete= True
    )
    oauth_accounts: "OAuthAccount"= Relationship(
        back_populates="user",
        cascade_delete= True
        )
    garages: list["Garage"] = Relationship(
    back_populates="owner",
    cascade_delete=True,
    )
    valet_assignments: list["GarageValet"] = Relationship(
    back_populates="valet",
    cascade_delete=True,
    )
    cars: list["Car"] = Relationship(
    back_populates="owner",
    cascade_delete=True,
    )
    parking_sessions: list["ParkingSession"] = Relationship(
    back_populates="user",
    cascade_delete=True,
    )
    subscriptions: list["Subscription"] = Relationship(
    back_populates="user",
    cascade_delete=True,
    )
    payments: list["Payment"] = Relationship(
    back_populates="user",
    cascade_delete=True,
    )
    wallet: "Wallet" = Relationship(
    back_populates="user",
    cascade_delete=True,
    )
    credit_cards: list["CreditCard"] = Relationship(
    back_populates="user",
    cascade_delete=True,
    )


    def __repr__(self) -> str:
        return f"<User {self.email}>"


class Password(SQLModel, table=True):
    __tablename__ = "passwords"

    id: uuid.UUID = Field(
    default_factory=uuid.uuid4,
    primary_key=True,
    index=True,
    nullable=False
    )
    
    user_id: uuid.UUID = Field(
        foreign_key="users.id",
        primary_key=True,
        nullable=False,
        index=True
    )
    hashed_password: str = Field(nullable=False)

    created_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    updated_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(
        DateTime(timezone=True),
        nullable=False,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

    user: User = Relationship(back_populates="password")


class OAuthAccount(SQLModel, table=True):
    __tablename__ = "oauth_accounts"

    id: uuid.UUID = Field(
    default_factory=uuid.uuid4,
    primary_key=True,
    index=True,
    nullable=False
    )

    user_id: uuid.UUID = Field(foreign_key="users.id",nullable=False,index=True)

    provider: str = Field(index=True,nullable=False) 

    provider_account_id: str = Field(index=True,unique=True,nullable=False)

    created_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    updated_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(
        DateTime(timezone=True),
        nullable=False,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)

    user: User = Relationship(back_populates="oauth_accounts")


class Profile(SQLModel, table=True):
    __tablename__ = "profiles"

    id: uuid.UUID = Field(
    default_factory=uuid.uuid4,
    primary_key=True,
    index=True,
    nullable=False
    )

    user_id:uuid.UUID = Field(unique=True,index=True,foreign_key="users.id",nullable=False)

    first_name: str = Field(max_length=255,nullable=False)

    last_name: str = Field(max_length=255,nullable=False)

    profile_picture: str | None = Field(default=None, nullable=True)

    phone_number: str | None = Field(regex=r"^[0-9]{11,15}$",nullable=True, min_length=11, max_length=15,unique=True)

    address: str | None = Field(default=None, nullable=True)
    
    created_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    updated_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(
        DateTime(timezone=True),
        nullable=False,
        onupdate=lambda: datetime.now(timezone.utc),
    ),
)
    # Relationships
    user: User = Relationship(back_populates="profile")

    def __repr__(self) -> str:
        return f"<Profile {self.user_id}>"