from pydantic import BaseModel, Field
from datetime import datetime, timezone
import uuid
from sqlmodel import SQLModel, Field, Relationship, select
from sqlalchemy import Column, Integer
from enum import Enum


class WalletReadResponse(BaseModel):
    id: str = Field(..., description="Unique identifier for the wallet")
    user_id: str = Field(..., description="ID of the user who owns the wallet")
    balance: int = Field(..., description="Current wallet balance in piastres")
    currency: str = Field(..., description="Currency code (e.g. EGP)")
    updated_at: datetime = Field(..., description="Last updated timestamp in ISO format")

class WalletAddBalanceRequest(BaseModel):
    amount: int = Field(..., gt=0, description="Amount to add in EGP")
    credit_card_id:uuid.UUID | None

class WalletInfo(BaseModel):
    id: str
    balance: int
    currency: str
    updated_at: datetime | None = None



    
class WalletAddBalanceResponse(BaseModel):
    message: str = "Balance added successfully"
    wallet: WalletInfo
    transaction_id: str
    
    