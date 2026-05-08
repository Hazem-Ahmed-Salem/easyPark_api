from fastapi import  HTTPException,UploadFile, Request,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select,delete, update
from sqlalchemy.orm import selectinload, outerjoin
from src.domain.car.utils import normalize_plate, to_car_response
from src.domain.profile.utils import to_profile_response
from src.models.user import User, Profile,OAuthAccount
from src.models.car import Car
from src.schemas.car import CarAddRequest
import uuid
import os

UPLOAD_DIR = "uploads/cars"
os.makedirs(UPLOAD_DIR, exist_ok=True) 

async def fetch_my_cars(
    current_user: User ,
    db: AsyncSession 
):
    result = await db.execute(
        select(Car)
        .where(Car.owner_id == current_user.id)
    )

    cars = result.scalars().all()
    if not cars:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cars not found")
    else:
        return [await to_car_response(car) for car in cars]


async def add_car(
    car: CarAddRequest,
    file: UploadFile | None ,
    current_user: User,
    db: AsyncSession
):
    # ✅ Save file
    filename = f"{uuid.uuid4()}.jpg"
    file_path = os.path.join(UPLOAD_DIR, filename)
    if file:
        with open(file_path, "wb") as buffer:
            buffer.write(await file.read())

    try:
        plate = normalize_plate(car.plate)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    # ✅ Store path (or URL later)
    new_car = Car(
        owner_id=current_user.id,
        brand=car.brand,
        model=car.model,
        year=car.year,
        color=car.color,
        plate=plate,
        plate_region=car.plate_region,
        photo= f"/{file_path}" if file else None  # now it's a string path ✔️
    )
    try:
        db.add(new_car)
        await db.commit()
        await db.refresh(new_car)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Car with this plate already exists.")
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

    return await to_car_response(new_car)

async def update_car(
    car_id: str,
    data: CarAddRequest,
    car_image: UploadFile | None,
    current_user: User,
    db: AsyncSession
):
    try:
        car_id = uuid.UUID(car_id)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"{e}"
        )

    result = await db.execute(
        select(Car)
        .where(Car.id == car_id)
    )

    car = result.scalar_one_or_none()

    if not car:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Car not found"
        )

    if car.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this car"
        )

    # Update image only if provided
    if car_image is not None:
        filename = f"{car.id}.jpg"
        file_path = os.path.join(UPLOAD_DIR, filename)

        with open(file_path, "wb") as buffer:
            buffer.write(await car_image.read())

        car.photo = f"/uploads/cars/{filename}"

    # Update only non-null fields
    if data.brand is not None:
        car.brand = data.brand

    if data.model is not None:
        car.model = data.model

    if data.year is not None:
        car.year = data.year

    if data.color is not None:
        car.color = data.color

    if data.plate is not None:
        car.plate = normalize_plate(data.plate)

    if data.plate_region is not None:
        car.plate_region = data.plate_region

    try:
        await db.commit()
        await db.refresh(car)

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Car with this plate already exists."
        )

    except Exception as e:
        await db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    return await to_car_response(car)

async def delete_car(
    car_id: str,
    current_user: User,
    db: AsyncSession
):
    car = await db.get(Car, uuid.UUID(car_id))
    if not car:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Car not found")
    if car.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this car")
    
    try:
        await db.delete(car)
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    
    return {"detail": "Car deleted successfully"}