import uuid
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from fastapi import HTTPException, status

from src.models import GaragePricing
from src.schemas.garage_pricing import GaragePricingCreate, GaragePricingRead, GaragePricingUpdate
from src.domain.garage_pricing.utils import _get_or_404, _assert_garage_ownership

async def create_garage_pricing(
    db: AsyncSession,
    data: GaragePricingCreate,
) -> GaragePricing:
    """
    Add a new pricing plan to a garage.
    Enforces the DB-level uniqueness (one plan per pricing_type per garage)
    but also does an upfront check to give a cleaner error message.
    """
    query = await db.execute(
        select(GaragePricing).where(
            GaragePricing.pricing_type == data.pricing_type,
        )
    )
    existing =  query.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A {data.pricing_type} pricing plan already exists for this garage.",
        )

    pricing = GaragePricing(
        **data.model_dump(),
    )
    db.add(pricing)
    await db.commit()
    await db.refresh(pricing)
    return pricing



async def get_pricing_by_id(
    db: AsyncSession,
    pricing_id: uuid.UUID,
    garage_id: uuid.UUID,
) -> GaragePricing:
    pricing = await _get_or_404(db, pricing_id)
    await _assert_garage_ownership(pricing, garage_id)
    return pricing



async def get_all_garage_pricing(
    db: AsyncSession,
    garage_id: str,
    active_only: bool = False,
) -> list[GaragePricingRead]:
    """
    List all pricing plans for a garage.
    Pass active_only=True to filter out deactivated plans (useful for public endpoints).
    """
    query = select(GaragePricing).where(GaragePricing.garage_id == garage_id)

    if active_only:
        query = query.where(GaragePricing.is_active)  

    result = await db.execute(query)
    pricing:list[GaragePricingRead] = result.scalars().all()
    return pricing


# async def get_pricing_by_type(
#     db: AsyncSession,
#     garage_id: uuid.UUID,
#     pricing_type: PricingType,
# ) -> GaragePricing | None:
#     """Fetch a specific pricing type for a garage — returns None if not set up."""
#     result = await db.exec(
#         select(GaragePricing).where(
#             GaragePricing.garage_id == garage_id,
#             GaragePricing.pricing_type == pricing_type,
#         )
#     )
#     return result.first()

async def update_garage_pricing(
    db: AsyncSession,
    pricing_id: uuid.UUID,
    garage_id: uuid.UUID,
    data: GaragePricingUpdate,
) -> GaragePricing:
    pricing = await get_pricing_by_id(db, pricing_id, garage_id)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(pricing, field, value)

    db.add(pricing)
    await db.commit()
    await db.refresh(pricing)
    return pricing


async def toggle_pricing_active(
    db: AsyncSession,
    pricing_id: uuid.UUID,
    garage_id: uuid.UUID,
) -> GaragePricing:
    """Flip is_active without a full update payload — useful for a dedicated toggle endpoint."""
    pricing = await get_pricing_by_id(db, pricing_id, garage_id)
    pricing.is_active = not pricing.is_active
    db.add(pricing)
    await db.commit()
    await db.refresh(pricing)
    return pricing


async def delete_garage_pricing(
    db: AsyncSession,
    pricing_id: uuid.UUID,
    garage_id: uuid.UUID,
) -> None:
    """
    Hard delete. Consider using toggle_pricing_active instead
    if the plan was ever used in a parking session or subscription.
    """
    pricing = await get_pricing_by_id(db, pricing_id, garage_id)
    await db.delete(pricing)
    await db.commit()