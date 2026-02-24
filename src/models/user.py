"""SQLAlchemy model for the users table."""

import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel,Relationship


class UserRole(str, Enum):
    DRIVER = "driver"
    GARAGE_OWNER = "garage_owner"
    VALET = "valet"
    ADMIN = "admin"

class User(SQLModel, table=True):
    __tablename__ = "users"

    id:uuid.UUID = Field(default_factory=uuid.uuid4,index=True, primary_key=True,nullable=False)

    email: str  = Field(index=True, unique=True, nullable=False) 

    username: str | None = Field(default=None, index=True, unique=True, nullable=True)

    hashed_password: str = Field(nullable=False)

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

    def __repr__(self) -> str:
        return f"<User {self.email}>"
