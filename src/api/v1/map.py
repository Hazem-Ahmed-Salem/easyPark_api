from fastapi import APIRouter, Depends, HTTPException, Request,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from src.db.session import get_db
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.garage.services import create_garage, fetch_all_garages, fetch_nearby_garages
from src.domain.garage.utils import to_garage_out
from src.schemas.garage import GarageCreate, GarageMapOut, GarageOut





router = APIRouter(prefix="/api/v1/map", tags=["Map"])

@router.post(
    "/garages",
    response_model=GarageOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_garage_endpoint(
    data: GarageCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user), 
):
    try:
        garage = await create_garage(
            db=db,
            data=data,
            owner_id=current_user.id,
        )
    except IntegrityError as e:
        raise HTTPException(status_code=400, detail="Garage with this name or phone number already exists.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    return to_garage_out(garage)


@router.get("/garages/nearby", response_model=list[GarageMapOut])
async def nearby_garages(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius: int = Query(5000, le=1000000),
    limit: int = Query(100, le=200),
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await fetch_nearby_garages(db, lat, lng, radius, limit)


@router.get("/garages/all", response_model=list[GarageOut])
async def all_garages(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    result = await fetch_all_garages(db)

    return [to_garage_out(garage) for garage in result]