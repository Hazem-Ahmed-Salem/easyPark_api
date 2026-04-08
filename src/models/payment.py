"""Payment model."""

import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel, Relationship, DateTime
from sqlalchemy import Column, CheckConstraint


class PaymentProvider(str, Enum):
    STRIPE = "stripe"
    PAYMOB = "paymob"


class PaymentTransactionStatus(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    PENDING = "pending"


class Payment(SQLModel, table=True):
    __tablename__ = "payments"

    __table_args__ = (
        CheckConstraint(
            "(subscription_id IS NULL) != (parking_session_id IS NULL)",
            name="ck_payment_single_reference",
        ),
    )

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

    subscription_id: uuid.UUID | None = Field(
        default=None,
        foreign_key="subscriptions.id",
        nullable=True,
        index=True,
    )

    parking_session_id: uuid.UUID | None = Field(
        default=None,
        foreign_key="parking_sessions.id",
        nullable=True,
        index=True,
    )

    # Stored in piastres
    amount: int = Field(nullable=False, gt=0)

    currency: str = Field(
        default="EGP",
        max_length=3,
        nullable=False,
    )

    payment_provider: PaymentProvider = Field(nullable=False)

    # ID returned by Paymob — for webhooks and reconciliation
    provider_payment_id: str = Field(
        unique=True,
        index=True,
        nullable=False,
    )

    status: PaymentTransactionStatus = Field(
        default=PaymentTransactionStatus.PENDING,
        nullable=False,
    )

    # Only stamped when webhook confirms success
    paid_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    # Relationships
    user: "User" = Relationship(back_populates="payments")
    subscription: "Subscription | None" = Relationship(back_populates="payments")
    parking_session: "ParkingSession | None" = Relationship(back_populates="payment")

    def __repr__(self) -> str:
        return f"<Payment {self.provider_payment_id} - {self.status}>"