# schemas/garage_pricing.py

from pydantic import BaseModel, Field
import uuid
from datetime import datetime
from src.models import Type


class GaragePricingCreate(BaseModel):
    garage_id:str
    pricing_type: Type
    price: int = Field(gt=0, description="Price in piastres")
    max_cap: int | None = Field(default=None, gt=0)
    is_active: bool = True


class GaragePricingUpdate(BaseModel):
    """All fields optional — only provided fields are applied."""
    price: int | None = Field(default=None, gt=0, description="Price in piastres")
    max_cap: int | None = Field(default=None, gt=0)
    is_active: bool | None = None

    # Note: pricing_type is intentionally excluded.
    # Changing a plan's type would break the uq_garage_pricing_type constraint.
    # Operators should delete + recreate instead.


class GaragePricingRead(BaseModel):
    id: uuid.UUID
    garage_id: uuid.UUID
    pricing_type: Type
    price: int
    max_cap: int | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}