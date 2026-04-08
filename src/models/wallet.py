"""Wallet and wallet transaction models."""

import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel, Relationship, DateTime
from sqlalchemy import Column, Integer


class WalletTransactionType(str, Enum):
    CREDIT = "credit"
    DEBIT = "debit"


class WalletReferenceType(str, Enum):
    SUBSCRIPTION = "subscription"
    PARKING_SESSION = "parking_session"
    MANUAL = "manual"
    REFUND = "refund"


class Wallet(SQLModel, table=True):
    __tablename__ = "wallets"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )

    user_id: uuid.UUID = Field(
        foreign_key="users.id",
        unique=True,
        nullable=False,
        index=True,
    )

    # Stored in piastres, server_default ensures DB-level safety
    balance: int = Field(
        default=0,
        sa_column=Column(Integer, nullable=False, server_default="0"),
    )

    currency: str = Field(
        default="EGP",
        max_length=3,
        nullable=False,
    )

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
    user: "User" = Relationship(back_populates="wallet")
    transactions: list["WalletTransaction"] = Relationship(
        back_populates="wallet",
        cascade_delete=True,
    )

    def __repr__(self) -> str:
        return f"<Wallet user={self.user_id} balance={self.balance}>"


class WalletTransaction(SQLModel, table=True):
    __tablename__ = "wallet_transactions"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )

    wallet_id: uuid.UUID = Field(
        foreign_key="wallets.id",
        nullable=False,
        index=True,
    )

    # Stored in piastres
    amount: int = Field(nullable=False, gt=0)

    type: WalletTransactionType = Field(nullable=False)

    reference_type: WalletReferenceType = Field(nullable=False)

    # Points to parking_session.id, subscription.id, etc.
    reference_id: uuid.UUID = Field(nullable=False, index=True)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    # No updated_at — transactions are immutable by design
    wallet: Wallet = Relationship(back_populates="transactions")

    def __repr__(self) -> str:
        return f"<WalletTransaction {self.type} {self.amount}>"