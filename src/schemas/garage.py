from pydantic import BaseModel
import uuid


class GarageOut(BaseModel):
    id: uuid.UUID
    name: str
    latitude: float
    longitude: float
    distance: float  # computed field

    class Config:
        from_attributes = True