"""Parking session model."""

import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel, Relationship, DateTime
from sqlalchemy import Column


class SessionStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELED = "canceled"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    REFUNDED = "refunded"
    FAILED = "failed"


class ParkingSession(SQLModel, table=True):
    __tablename__ = "parking_sessions"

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

    garage_id: uuid.UUID = Field(
        foreign_key="garages.id",
        nullable=False,
        index=True,
    )

    car_id: uuid.UUID = Field(
        foreign_key="cars.id",
        nullable=False,
        index=True,
    )

    status: SessionStatus = Field(
        default=SessionStatus.ACTIVE,
        nullable=False,
    )

    payment_status: PaymentStatus = Field(
        default=PaymentStatus.PENDING,
        nullable=False,
    )

    start_time: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    end_time: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )

    # Locked at session start, stored in piastres
    total_price: int | None = Field(default=None, nullable=True)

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
    user: "User" = Relationship(back_populates="parking_sessions")
    garage: "Garage" = Relationship(back_populates="parking_sessions")
    car: "Car" = Relationship(back_populates="parking_sessions")
    payment: "Payment" = Relationship(back_populates="parking_session")

    def __repr__(self) -> str:
        return f"<ParkingSession user={self.user_id} garage={self.garage_id}>"