"""SQLAlchemy model for the refresh_tokens table."""

import uuid
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel,Relationship,DateTime
from sqlalchemy import Column

class RefreshToken(SQLModel, table=True):
    __tablename__ = "refresh_tokens"

    id: uuid.UUID = Field(default_factory=uuid.uuid4,index=True, primary_key=True,nullable=False)
    user_id: uuid.UUID = Field(foreign_key="users.id",index=True, nullable=False)
    token_hash: str = Field(nullable=False)
    jti: str = Field(unique=True, index=True, nullable=False)
    expires_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    revoked: bool = Field(default=False)
    
    created_at: datetime = Field(
    default_factory=lambda: datetime.now(timezone.utc),
    sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    

    user: "User" = Relationship(back_populates="refresh_tokens")

    def __repr__(self) -> str:
        return f"<RefreshToken jti={self.jti} revoked={self.revoked}>"
