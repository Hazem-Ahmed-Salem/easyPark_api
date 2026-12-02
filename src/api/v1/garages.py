import uuid

from fastapi import APIRouter, Depends, HTTPException,status  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from src.db.session import get_db
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.garage.services import create_garage, delete_existing_garage, get_garage_by_id, toggle_garage_status, update_existing_garage
from src.domain.garage.utils import to_garage_out
from src.schemas.garage import GarageCreate, GarageOut





router = APIRouter(prefix="/api/v1/garage", tags=["Garage"])

@router.post(
    "/",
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


## TODO: Add update endpoint for garage
@router.put("/{garage_id}")
async def update_garage_endpoint(
    garage_id: int,
    data: GarageCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user), 
):
    return await update_existing_garage(garage_id, data, db, current_user)

@router.get("/{garage_id}")
async def get_garage_endpoint(
    garage_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user), 
):
    return await get_garage_by_id(garage_id, db)

@router.patch("/inactivate/{garage_id}")
async def toggle_garage_status_endpoint(
    garage_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user), 
):
    return await toggle_garage_status(garage_id, db, current_user)



## TODO: Add delete endpoint for garage
@router.delete("/delete/{garage_id}")
async def delete_garage_endpoint(
    garage_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user), 
):
    return await delete_existing_garage(garage_id, db, current_user)
    

