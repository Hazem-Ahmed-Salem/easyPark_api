from pydantic import BaseModel, Field
import uuid


class GarageOut(BaseModel):
    id: uuid.UUID
    name: str
    latitude: float
    longitude: float
    max_spots: int
    has_valet: bool
    phone_number: str | None = None

    class Config:
        from_attributes = True
    

class GarageCreate(BaseModel):
    name: str = Field(..., max_length=255)
    latitude: float
    longitude: float
    max_spots: int = Field(..., gt=0)
    phone_number: str | None = None
    has_valet: bool = False

class GarageMapOut(BaseModel):
    id: uuid.UUID
    name: str
    latitude: float
    longitude: float
    phone_number: str | None = None
    max_spots: int
    has_valet: bool
    #free_spots: int = Field(..., ge=0)
    
    class Config:
        from_attributes = True
