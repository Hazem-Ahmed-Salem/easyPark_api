"""Credit Card model."""

import uuid
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel, Relationship
from sqlalchemy import Column, DateTime


class CreditCard(SQLModel, table=True):
    __tablename__ = "credit_cards"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )

    user_id: uuid.UUID = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
    )

    card_holder_name:str | None = Field(
        max_length=255,
        nullable=True
    )

    card_number: str = Field(
        max_length=20,
        nullable=False,
    )

    exp_month: int = Field(
        nullable=False,
        ge=1,
        le=12,
    )

    exp_year: int = Field(
        nullable=False,
        ge=2024, 
    )

    
    hashed_cvv: str = Field(
        nullable=False,
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    # Relationships
    user: "User" = Relationship(back_populates="credit_cards")

    def __repr__(self) -> str:
        return f"<CreditCard {self.id} - {self.user_id}>"