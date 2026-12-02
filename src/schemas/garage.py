from pydantic import BaseModel, Field
import uuid

from src.models.garage import PricingType


class GarageOut(BaseModel):
    id: uuid.UUID
    name: str
    lat: float
    lng: float
    max_spots: int
    has_valet: bool
    phone_number: str | None = None
    freespace:int = 0
    occupancy: float | None = None  # New field for occupancy prediction

    class Config:
        from_attributes = True
    

class GarageCreate(BaseModel):
    name: str = Field(..., max_length=255)
    latitude: float
    longitude: float
    max_spots: int = Field(..., gt=0)
    phone_number: str | None = None
    has_valet: bool = False

class GaragePriceOut(BaseModel):
    id: uuid.UUID
    pricing_type:PricingType
    price:int
    max_cap: int
    
    class Config:
        from_attributes = True


class GarageMapOut(BaseModel):
    id: uuid.UUID
    name: str
    lat: float
    lng: float
    phone_number: str | None = None
    max_spots: int
    has_valet: bool
    
    
    class Config:
        from_attributes = True


class GarageWithPricesOut(GarageOut):
    pricing: list[GaragePriceOut] = Field(default_factory=list)