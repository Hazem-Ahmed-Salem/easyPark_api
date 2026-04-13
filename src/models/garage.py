"""SQLAlchemy models for garages, pricing, and valet assignments."""

import uuid
from enum import Enum
from geoalchemy2 import Geography
from typing import Optional, Any
from datetime import datetime, timezone
from sqlmodel import Field, Index, SQLModel, Relationship, DateTime
from sqlalchemy import Column, Float, UniqueConstraint
from geoalchemy2.elements import WKBElement
from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import Point
from pydantic import ConfigDict


# ──────────────────────────────────────────
# Enums
# ──────────────────────────────────────────

class PricingType(str, Enum):
    HOURLY = "hourly"
    DAILY = "daily"
    MONTHLY = "monthly"


class GarageStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"  # admin can suspend


# ──────────────────────────────────────────
# Garage
# ──────────────────────────────────────────

class Garage(SQLModel, table=True):
    __tablename__ = "garages"
    __table_args__ = (
    Index("idx_garage_location_gist", "location", postgresql_using="gist"),
)
    model_config = ConfigDict(arbitrary_types_allowed=True)


    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )

    owner_id: uuid.UUID = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
    )

    name: str = Field(max_length=255, nullable=False,unique=True,)

    phone_number: str | None = Field(
        default=None,
        regex=r"^[0-9]{11,15}$",
        min_length=11,
        max_length=15,
        nullable=True,
        unique=True,
    )

    # Location — indexed for geo queries
    location: WKBElement = Field(
    sa_column=Column(
        Geography(geometry_type="POINT", srid=4326),
        nullable=False,  
    )
)
    # latitude: float = Field(
    #     sa_column=Column(Float, nullable=False, index=True)
    # )
    # longitude: float = Field(
    #     sa_column=Column(Float, nullable=False, index=True)
    # )
    
    max_spots: int = Field(nullable=False, gt=0)

    status: GarageStatus = Field(
        default=GarageStatus.ACTIVE,
        nullable=False,
    )

    has_valet: bool = Field(default=False, nullable=False)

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
    owner: "User" = Relationship(back_populates="garages")
    pricing: list["GaragePricing"] = Relationship(
        back_populates="garage",
        cascade_delete=True,
    )
    valets: list["GarageValet"] = Relationship(
        back_populates="garage",
        cascade_delete=True,
    )
    parking_sessions: list["ParkingSession"] = Relationship(
    back_populates="garage",
    )
    
    def set_location(self, lat: float, lng: float):
        self.location = from_shape(Point(lng, lat), srid=4326)

    def get_lat_lng(self) -> tuple[float, float]:
        point = to_shape(self.location)
        return point.y, point.x

    def __repr__(self) -> str:
        return f"<Garage {self.name}>"


# ──────────────────────────────────────────
# Garage Pricing
# ──────────────────────────────────────────

class GaragePricing(SQLModel, table=True):
    __tablename__ = "garage_pricing"

    __table_args__ = (
        # One pricing type per garage — no duplicate hourly plans etc.
        UniqueConstraint("garage_id", "pricing_type", name="uq_garage_pricing_type"),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )

    garage_id: uuid.UUID = Field(
        foreign_key="garages.id",
        nullable=False,
        index=True,
    )

    pricing_type: PricingType = Field(nullable=False)

    price: int = Field(nullable=False, gt=0)

    max_cap: int | None = Field(default=None, nullable=True, gt=0)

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
    garage: Garage = Relationship(back_populates="pricing")

    def __repr__(self) -> str:
        return f"<GaragePricing {self.garage_id} - {self.pricing_type}>"


# ──────────────────────────────────────────
# Garage Valet (association)
# ──────────────────────────────────────────

class GarageValet(SQLModel, table=True):
    __tablename__ = "garage_valets"

    __table_args__ = (
        # A valet can only be assigned once per garage
        UniqueConstraint("garage_id", "valet_id", name="uq_garage_valet"),
    )

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )

    garage_id: uuid.UUID = Field(
        foreign_key="garages.id",
        nullable=False,
        index=True,
    )

    valet_id: uuid.UUID = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
    )

    is_active: bool = Field(default=True, nullable=False)

    assigned_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    # Relationships
    garage: Garage = Relationship(back_populates="valets")
    valet: "User" = Relationship(back_populates="valet_assignments")

    def __repr__(self) -> str:
        return f"<GarageValet garage={self.garage_id} valet={self.valet_id}>"