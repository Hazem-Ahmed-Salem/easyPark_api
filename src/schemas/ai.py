from pydantic import BaseModel, Field
from typing import Annotated
import datetime


class GarageAvailRequest(BaseModel):
    ParkingLocation: Annotated[str, Field(..., description="What Parking user want")]
    TrafficConditionNearby: Annotated[str, Field(default="low", description="How is the traffic")]
    QueueLength: Annotated[int, Field(default=6, description="How many cars are in the queue")]
    IsSpecialDay: Annotated[int, Field(default=0, description="Is today a holiday")]
    Hour: Annotated[int, Field(..., description="When do you want to park")]
    day: Annotated[str, Field(..., description="in which day you want to park")]


class CarCountOut(BaseModel):
    name: str
    car_count: int

class FreeSpaceOut(BaseModel):
    name: str
    AvailableSpaces: int
    
class AvailabilityRequest(BaseModel):
    garage_id:str
    datetime:datetime.datetime

class AvailabilityResponse(BaseModel):
    garage_name:str
    availability: float