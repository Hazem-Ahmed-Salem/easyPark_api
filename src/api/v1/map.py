from fastapi import APIRouter, Depends, HTTPException,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
from src.db.session import get_db
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.garage.services import fetch_garage_by_id , fetch_all_garages, fetch_nearby_garages, search_garages
from src.domain.garage.utils import build_garage_response, build_garages_response_orm, count_available_spaces, retrieve_freespace_path, retrieve_occupancy_prediction, to_garage_out
from src.domain.sessions.services import fetch_all_active_sessions
from src.schemas.garage import  GarageWithPricesOut
from src.schemas.ai import FreeSpaceOut,AvailabilityRequest,AvailabilityResponse
from src.schemas.parking_session import GarageActiveSessionsOut
import asyncio


router = APIRouter(prefix="/api/v1/map", tags=["Map"])



# @router.get("/garages/nearby", response_model=list[GarageWithPricesOut])
# async def nearby_garages(
#     lat: float = Query(..., ge=-90, le=90),
#     lng: float = Query(..., ge=-180, le=180),
#     radius: int = Query(10000, le=1000000),
#     limit: int = Query(10, le=200),
#     # current_user = Depends(get_current_user),
#     db: AsyncSession = Depends(get_db),
# ):
#     rows = await fetch_nearby_garages(db, lat, lng, radius, limit)
#     try:
#         occupancy_data = await retrieve_occupancy_prediction([str(row["name"]) for row in rows])
#         print("Occupancy data:", occupancy_data)
#     except httpx.HTTPError as e:
#         raise HTTPException(status_code=500, detail="Error fetching occupancy data") from e
    
#     return build_garage_response(rows, occupancy_data)


@router.get("/garages/all", response_model=list[GarageWithPricesOut])
async def all_garages(
    db: AsyncSession = Depends(get_db),
    # current_user = Depends(get_current_user),
):
    result = await fetch_all_garages(db)
    garage_names = [str(item.name) for item in result]
    active_sessions:list[GarageActiveSessionsOut] = await fetch_all_active_sessions(db)
    car_count = await retrieve_freespace_path(garage_names) 
    return build_garages_response_orm(result, car_count=car_count,active_sessions=active_sessions)


# @router.get("/garages/freespace",response_model=FreeSpaceOut)
# async def get_free_space(
#     garage_id: str = Query(..., description="ID of the garage to check for free spaces"),
#     name: str = Query(..., description="Name of the parking location"),
#     # current_user = Depends(get_current_user),
#     db: AsyncSession = Depends(get_db)
# ):
        
#     garage_db = await fetch_all_garages(db)
#     garage_names = [str(item.name) for item in garage_db]
#     car_count = await retrieve_freespace_path(garage_names) 
#     available_spaces = await count_available_spaces(car_count, garage_db)
#     if not car_count or not garage_db or (name != garage_db.name):
#         raise HTTPException(status_code=404, detail="Parking location not found or some error occurred")
#     else:
#         return FreeSpaceOut(name=name, AvailableSpaces=available_spaces)

@router.post("/availability",response_model=AvailabilityResponse)
async def get_availability(
    data: AvailabilityRequest,
    db:AssertionError = Depends(get_db)
):
    garage = await fetch_garage_by_id(db,data.garage_id)
    garage_name:str= garage.name 
    availability = await retrieve_occupancy_prediction(garage_name,data.datetime)
    
    return AvailabilityResponse(
        garage_name=garage_name,
        availability=availability["availability"]
    )
    

@router.get("/garages/search", response_model=list[GarageWithPricesOut])
async def search_garages_endpoint(
    query: str = Query(..., description="Search query for garage names"),
    db: AsyncSession = Depends(get_db),
    # current_user = Depends(get_current_user),
):
   
    result = await search_garages(db, query)
    garage_names = [str(item.name) for item in result]
    active_sessions:list[GarageActiveSessionsOut] = await fetch_all_active_sessions(db)
    car_count = await retrieve_freespace_path(garage_names)
    return build_garages_response_orm(result,active_sessions=active_sessions,car_count=car_count)