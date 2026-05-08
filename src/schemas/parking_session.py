import uuid
from datetime import datetime, timezone
from fastapi import Form
from pydantic import BaseModel,Field ,model_validator
from typing import Optional
from src.models.session import  SessionStatus, Type
from src.schemas.car import CarResponse


class ParkingSessionRefund(BaseModel):
    message:str = "Refund has been successfully add to your wallet "
    amount: int
    wallet_id: str | None
    class Config:
        from_attributes = True
    
class ParkingSessionStartRequest(BaseModel):
    car_id: str = Field(..., description="ID of the car to start a parking session with")
    garage_id: str = Field(..., description="ID of the garage to start a parking session in")
    session_type: Type = Field(..., description="Type of the parking session (hourly, daily)")
    expected_hours: Optional[int] = None
    expected_days: Optional[int] = None
    
    @model_validator(mode="after")
    def validate_expected_fields(self):
        if self.session_type == Type.HOURLY:
            if self.expected_hours is None:
                raise ValueError("expected_hours is required for hourly sessions")
            if self.expected_days is not None :
                raise ValueError("expected_days should not be provided for hourly sessions")

        elif self.session_type == Type.DAILY:
            if self.expected_days is None:
                raise ValueError("expected_days is required for daily sessions")
            if self.expected_hours is not None:
                raise ValueError("expected_hours should not be provided for daily sessions")

        return self
    @model_validator(mode="after")
    def validate_limits(self):
        if self.session_type == Type.HOURLY:
            if self.expected_hours and self.expected_hours > 24:
                raise ValueError("Hourly sessions cannot exceed 24 hours")

        if self.session_type == Type.DAILY:
            if self.expected_days and self.expected_days > 30:
                raise ValueError("Daily sessions cannot exceed 30 days")

        return self

class ParkingSessionReserveRequest(BaseModel):
    car_id: str = Field(..., description="ID of the car to start a parking session with")
    garage_id: str = Field(..., description="ID of the garage to start a parking session in")
    session_type: Type = Field(..., description="Type of the parking session (hourly, daily)")
    start_time: datetime = Field(..., description="Start time for the reserved parking session")
    end_time: datetime = Field(..., description="End time for the reserved parking session")

class ParkingSessionOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    garage_id: uuid.UUID
    car: CarResponse | None
    status: SessionStatus | str
    type: Type
    total_price: int | None
    upfront: int
    remaining_price: int | None
    expected_hours: int | None
    expected_days: int | None
    start_time: datetime
    end_time: datetime | None
    refund_amount: int | None

    class Config:
        from_attributes = True

class MonthlySubscriptionRequest(BaseModel):
    car_id: str = Field(..., description="ID of the car to start a parking session with")
    garage_id: str = Field(..., description="ID of the garage to start a parking session in")
    start_time: datetime = Field(..., description="Start time for the monthly subscription")

class MonthlySubscriptionOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    garage_id: uuid.UUID
    car: CarResponse
    status: SessionStatus
    type: Type
    total_price: int | None
    upfront: int
    start_time: datetime
    end_time: datetime 

    class Config:
        from_attributes = True
        
    
class ActiveParkingSessionOut(BaseModel):
    id: uuid.UUID
    garage_id: uuid.UUID
    user_id: uuid.UUID
    start_time: datetime
    status: SessionStatus

    class Config:
        from_attributes = True


class GarageActiveSessionsOut(BaseModel):
    garage_id: uuid.UUID
    garage_name: str
    sessions: list[ActiveParkingSessionOut]