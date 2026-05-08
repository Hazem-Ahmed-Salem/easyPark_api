"""SQLAlchemy model for the cars table."""

from enum import Enum
import uuid
from datetime import datetime, timezone
from sqlmodel import Field, SQLModel, Relationship, DateTime
from sqlalchemy import Column

class EgyptianGovernorate(str, Enum):
    CAIRO = "Cairo"
    GIZA = "Giza"
    ALEXANDRIA = "Alexandria"

    DAKAHLIA = "Dakahlia"
    RED_SEA = "Red Sea"
    BEHEIRA = "Beheira"
    FAYOUM = "Fayoum"
    GHARBIA = "Gharbia"
    ISMAILIA = "Ismailia"
    MENOFIA = "Menofia"
    MINYA = "Minya"
    QALYUBIA = "Qalyubia"
    NEW_VALLEY = "New Valley"
    SUEZ = "Suez"
    ASWAN = "Aswan"
    ASSIUT = "Assiut"
    BENI_SUEF = "Beni Suef"
    PORT_SAID = "Port Said"
    DAMIETTA = "Damietta"
    SHARQIA = "Sharqia"
    SOUTH_SINAI = "South Sinai"
    KAFR_EL_SHEIKH = "Kafr El Sheikh"
    MATROUH = "Matrouh"
    LUXOR = "Luxor"
    QENA = "Qena"
    NORTH_SINAI = "North Sinai"
    SOHAG = "Sohag"


class Car(SQLModel, table=True):
    __tablename__ = "cars"

    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True,
        nullable=False,
    )
    name:str | None = Field(
        default="car",
        nullable=True,
    )
    owner_id: uuid.UUID = Field(
        foreign_key="users.id",
        nullable=False,
        index=True,
    )

    brand: str = Field(max_length=100, nullable=False)
    model: str = Field(max_length=100, nullable=False)
    year: int = Field(ge=1900, nullable=False)
    
    color: str = Field(max_length=50, nullable=False)

    plate: str = Field(
        max_length=20,
        unique=True,
        index=True,
        nullable=False,
    )
    plate_region: EgyptianGovernorate = Field(default=EgyptianGovernorate.CAIRO, nullable=False)

    photo: str | None = Field(default=None, nullable=True)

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
    owner: "User" = Relationship(back_populates="cars")
    parking_sessions: list["ParkingSession"] = Relationship(
    back_populates="car",
    )

    def __repr__(self) -> str:
        return f"<Car {self.plate}>"