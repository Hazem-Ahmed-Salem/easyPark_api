from fastapi import APIRouter, Depends,UploadFile,File, HTTPException, Request,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from src.db.session import get_db
from src.models.user import User, UserRole, Profile
from fastapi import Form
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.car.services import add_car, delete_car, fetch_my_cars, update_car
from src.schemas.car import CarAddRequest
from typing import Optional

router = APIRouter(prefix="/api/v1/cars", tags=["Cars"])


@router.get("/me")
async def get_my_cars(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await fetch_my_cars(current_user, db)

@router.post("/add")
async def add_new_car(
    data: CarAddRequest = Depends(),
    image: Optional[UploadFile] = File(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await add_car(data, image, current_user, db)

## TODO: Add update endpoint for cars
@router.put("/update/{car_id}")
async def update_existing_car(
    car_id: str,
    data: CarAddRequest = Depends(),
    file: UploadFile = File(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await update_car(car_id, data, file, current_user, db)


## TODO: Add delete endpoint for cars
@router.delete("/delete/{car_id}")
async def delete_existing_car(
    car_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Implement delete logic here
    return await delete_car(car_id, current_user, db)
