from sqlalchemy import select
import uuid
from sqlmodel.ext.asyncio.session import AsyncSession
from fastapi import HTTPException, status

from src.models import GaragePricing



async def _get_or_404(
    db: AsyncSession,
    pricing_id: uuid.UUID,
) -> GaragePricing:
    pricing = await db.execute(
        select(GaragePricing)
        .where(GaragePricing.id == pricing_id)
    )
    pricing = pricing.scalar_one_or_none()
    if not pricing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pricing plan not found.",
        )
    return pricing


async def _assert_garage_ownership(
    pricing: GaragePricing,
    garage_id: uuid.UUID,
) -> None:
    """Prevent operators from touching another garage's pricing."""
    if pricing.garage_id != garage_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pricing plan does not belong to this garage.",
        )
        
        