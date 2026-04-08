"""Subscription plan and subscription models."""

import uuid
from enum import Enum
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel, Relationship, DateTime
from sqlalchemy import Column, UniqueConstraint


class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    CANCELED = "canceled"
    EXPIRED = "expired"
    PAST_DUE = "past_due"


class BillingInterval(str, Enum):
    MONTHLY = "monthly"
    YEARLY = "yearly"


class SubscriptionPlan(SQLModel, table=True):
    __tablename__ = "subscription_plans"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )

    name: str = Field(max_length=100, unique=True, nullable=False)

    description: str | None = Field(default=None, nullable=True)

    # Stored in piastres
    price: int = Field(nullable=False, gt=0)

    billing_interval: BillingInterval = Field(nullable=False)

    max_sessions_per_month: int | None = Field(
        default=None,
        nullable=True,
        gt=0,
    )

    is_active: bool = Field(default=True, nullable=False)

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
    subscriptions: list["Subscription"] = Relationship(
        back_populates="plan",
    )

    def __repr__(self) -> str:
        return f"<SubscriptionPlan {self.name}>"


class Subscription(SQLModel, table=True):
    __tablename__ = "subscriptions"

    __table_args__ = (
        UniqueConstraint(
            "user_id", "plan_id", "status",
            name="uq_user_plan_active",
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

    plan_id: uuid.UUID = Field(
        foreign_key="subscription_plans.id",
        nullable=False,
        index=True,
    )

    status: SubscriptionStatus = Field(
        default=SubscriptionStatus.ACTIVE,
        nullable=False,
    )

    start_date: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    end_date: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    auto_renew: bool = Field(default=True, nullable=False)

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
    user: "User" = Relationship(back_populates="subscriptions")
    plan: SubscriptionPlan = Relationship(back_populates="subscriptions")
    payments: list["Payment"] = Relationship(back_populates="subscription")

    def __repr__(self) -> str:
        return f"<Subscription user={self.user_id} plan={self.plan_id}>"