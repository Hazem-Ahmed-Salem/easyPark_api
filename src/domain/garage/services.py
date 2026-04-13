from sqlalchemy.ext.asyncio import AsyncSession
from src.models.garage import Garage
from src.schemas.garage import GarageCreate
from src.domain.garage.repo import get_nearby_garages
from sqlalchemy import select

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
    limit: int,
):
    return await get_nearby_garages(db, lat, lng, radius, limit)

async def fetch_all_garages(db: AsyncSession):
    garages = await db.execute(select(Garage).where(Garage.status == "ACTIVE"))
    return garages.scalars().all()