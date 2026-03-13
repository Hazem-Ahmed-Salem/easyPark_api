import uuid
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel,Relationship,DateTime
from sqlalchemy import Column 


class EmailVerifyToken(SQLModel, table=True):
    __tablename__ = "email_verify_tokens"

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
    token: str = Field(nullable=False, unique=True)
    expires_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    
    # Relationships
    user: "User" = Relationship(back_populates="email_verify_tokens")

    
    def __repr__(self) -> str:
        return f"<EmailVerifyToken user_id={self.user_id}>"
    

class EmailVerifyOTP(SQLModel, table=True):
    __tablename__ = "email_verify_otps"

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
    otp: str = Field(nullable=False)
    expires_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    
    # Relationships
    user: "User" = Relationship(back_populates="email_verify_otps")

    
    def __repr__(self) -> str:
        return f"<EmailVerifyOTP user_id={self.user_id}>"