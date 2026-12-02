
from fastapi import HTTPException, status

from sqlalchemy.ext.asyncio import AsyncSession
from src.domain.garage.utils import to_garage_out
from src.models.garage import Garage, GarageStatus,GaragePricing
from src.models.user import User
from src.schemas.garage import GarageCreate, GarageWithPricesOut
from src.domain.garage.repo import get_nearby_garages
from sqlalchemy import select,and_,or_
from sqlalchemy.orm import selectinload

async def create_garage(data: GarageCreate, db: AsyncSession, owner_id):
    garage = Garage(
        name=data.name,
        max_spots=data.max_spots,
        owner_id=owner_id,
        has_valet=data.has_valet,
        phone_number=data.phone_number,
    )

    # 👇 THIS is the correct way
    garage.set_location(data.latitude, data.longitude)

    db.add(garage)
    await db.commit()
    await db.refresh(garage)

    return garage


async def fetch_nearby_garages(
    db: AsyncSession,
    lat: float,
    lng: float,
    radius: int,
    limit: int ,
):
    return await get_nearby_garages(db, lat, lng, radius, limit)

async def fetch_all_garages(db: AsyncSession):
    result = await db.execute(
        select(Garage)
        .where(Garage.status == GarageStatus.ACTIVE)  # ✅ better than "ACTIVE"
        .options(
            selectinload(
                Garage.pricing.and_(GaragePricing.is_active)
            )
        )
    )

    return result.scalars().all()

async def fetch_garage_by_id(db: AsyncSession, garage_id: str)-> GarageWithPricesOut:
    result = await db.execute(
        select(Garage)
        .where(Garage.id == garage_id, Garage.status == GarageStatus.ACTIVE).options(
            selectinload(
                Garage.pricing.and_(GaragePricing.is_active)
            )
        )
    )

    garage = result.scalar_one_or_none()
    if not garage:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garage not found")

    return garage

async def update_existing_garage(
    garage_id: int,
    data: GarageCreate,
    db: AsyncSession,
    current_user: User,
):
    result = await db.execute(
        select(Garage)
        .where(Garage.id == garage_id, Garage.owner_id == current_user.id)
    )

    garage = result.scalar_one_or_none()
    if not garage:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garage not found")
    if garage.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this garage")

    garage.name = data.name
    garage.max_spots = data.max_spots
    garage.has_valet = data.has_valet
    garage.phone_number = data.phone_number
    garage.status = GarageStatus.ACTIVE  # Ensure status is set to ACTIVE on update
    garage.set_location(data.latitude, data.longitude)

    db.add(garage)
    await db.commit()
    await db.refresh(garage)

    return to_garage_out(garage)


async def get_garage_by_id(
    garage_id: str,
    db: AsyncSession,
):
    result = await db.execute(
        select(Garage)
        .where(Garage.id == garage_id)
    )

    garage = result.scalar_one_or_none()
    if not garage:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garage not found")
    
    return to_garage_out(garage)



async def toggle_garage_status(
    garage_id: int,
    db: AsyncSession,
    current_user: User,
):
    result = await db.execute(
        select(Garage)
        .where(Garage.id == garage_id, Garage.owner_id == current_user.id)
    )

    garage = result.scalar_one_or_none()
    if not garage:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garage not found")
    if garage.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this garage")

    if garage.status == GarageStatus.INACTIVE:
        garage.status = GarageStatus.ACTIVE  # Reactivate if already inactive
    else:
        garage.status = GarageStatus.INACTIVE  # Soft delete by setting status to INACTIVE
    db.add(garage)
    await db.commit()
    await db.refresh(garage)

    return to_garage_out(garage)

async def delete_existing_garage(
    garage_id: int,
    db: AsyncSession,
    current_user: User,
):
    result = await db.execute(
        select(Garage)
        .where(Garage.id == garage_id, Garage.owner_id == current_user.id)
    )

    garage = result.scalar_one_or_none()
    if not garage:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garage not found")
    if garage.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this garage")

    await db.delete(garage)
    await db.commit()

    return {"detail": "Garage deleted successfully"}


async def search_garages(db: AsyncSession, text: str):
    words = text.split()

    conditions = [
        Garage.name.ilike(f"%{word}%")
        for word in words
    ]
    
    stmt = (
        select(Garage)
        .where(
            Garage.status == GarageStatus.ACTIVE,
            or_(*conditions)   # all words must match
        )
        .options(
            selectinload(
                Garage.pricing.and_(GaragePricing.is_active)
            )
        )
    )

    result = await db.execute(stmt)
    return result.scalars().all()