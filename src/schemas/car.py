import uuid
from datetime import datetime
from fastapi import Form
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from src.models.car import EgyptianGovernorate


class CarAddRequest:
    def __init__(
        self,
        brand: Optional[str] = Form(None),
        model: Optional[str] = Form(None),
        year: Optional[int] = Form(None),
        color: Optional[str] = Form(None),
        plate: Optional[str] = Form(None),
        plate_region: Optional[str] = Form(None),
    ):
        self.brand = brand
        self.model = model
        self.year = year
        self.color = color
        self.plate = plate
        self.plate_region = plate_region       

class CarResponse(BaseModel):
    id: str
    owner_id: str
    brand: str
    model: str
    year: int
    color: str
    plate: str
    plate_region: str
    photo: str | None = None
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}
    
class CarSessionRequest(BaseModel):
    car_id: str = Field(..., description="ID of the car to start a parking session with")