# routes/garage_pricing.py

import uuid
from fastapi import APIRouter, Depends, status
from sqlmodel.ext.asyncio.session import AsyncSession

from src.db.session import get_db
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.garage_pricing.services import create_garage_pricing, delete_garage_pricing, get_all_garage_pricing, get_pricing_by_id, update_garage_pricing, toggle_pricing_active
from src.models.user import User
from src.schemas.garage_pricing import (
    GaragePricingCreate,
    GaragePricingUpdate,
    GaragePricingRead,
)
# from app.crud import garage_pricing as crud

router = APIRouter(prefix="/garages/{garage_id}/pricing", tags=["Garage Pricing"])


# ──────────────────────────────────────────
# POST /garages/{garage_id}/pricing
# ──────────────────────────────────────────

@router.post(
    "/",
    response_model=GaragePricingRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a pricing plan to a garage",
)
async def create_pricing(
    data: GaragePricingCreate,
    db: AsyncSession = Depends(get_db),
    # current_user: User = Depends(get_current_user),
):
    return await create_garage_pricing(db, data)


# ──────────────────────────────────────────
# GET /garages/{garage_id}/pricing
# ──────────────────────────────────────────

@router.get(
    "/",
    response_model=list[GaragePricingRead],
    status_code=status.HTTP_200_OK,
    summary="List all pricing plans for a garage",
)
async def list_pricing(
    garage_id: str,
    active_only: bool = False,
    db: AsyncSession = Depends(get_db),
    # current_user: User = Depends(get_current_user),
):
    return await get_all_garage_pricing(db, garage_id, active_only)
# ──────────────────────────────────────────
# GET /garages/{garage_id}/pricing/{pricing_id}
# ──────────────────────────────────────────

@router.get(
    "/{pricing_id}",
    response_model=GaragePricingRead,
    status_code=status.HTTP_200_OK,
    summary="Get a single pricing plan",
)
async def get_pricing(
    garage_id: uuid.UUID,
    pricing_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    # current_user: User = Depends(get_current_user),
):
    return await get_pricing_by_id(db, pricing_id, garage_id)

# ──────────────────────────────────────────
# PATCH /garages/{garage_id}/pricing/{pricing_id}
# ──────────────────────────────────────────

@router.patch(
    "/{pricing_id}",
    response_model=GaragePricingRead,
    status_code=status.HTTP_200_OK,
    summary="Update a pricing plan",
)
async def update_pricing(
    garage_id: uuid.UUID,
    pricing_id: uuid.UUID,
    data: GaragePricingUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await update_garage_pricing(db, pricing_id, garage_id, data)

# ──────────────────────────────────────────
# PATCH /garages/{garage_id}/pricing/{pricing_id}/toggle
# ──────────────────────────────────────────

@router.patch(
    "/{pricing_id}/toggle",
    response_model=GaragePricingRead,
    status_code=status.HTTP_200_OK,
    summary="Toggle a pricing plan active/inactive",
)
async def toggle_pricing(
    garage_id: uuid.UUID,
    pricing_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await toggle_pricing_active(db, pricing_id, garage_id)

# ──────────────────────────────────────────
# DELETE /garages/{garage_id}/pricing/{pricing_id}
# ──────────────────────────────────────────

@router.delete(
    "/{pricing_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a pricing plan",
)
async def delete_pricing(
    garage_id: uuid.UUID,
    pricing_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await delete_garage_pricing(db, pricing_id, garage_id)

