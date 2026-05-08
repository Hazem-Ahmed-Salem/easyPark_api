from fastapi import HTTPException
from src.models.garage import Garage
from src.schemas.garage import GarageOut, GarageWithPricesOut,GaragePriceOut
from src.schemas.parking_session import GarageActiveSessionsOut
from src.schemas.ai import GarageAvailRequest , CarCountOut
import requests
from src.core.config import settings
import pprint
import random
import httpx
from datetime import datetime
from zoneinfo import ZoneInfo


AI_URL = settings.AI_SERVICE_URL

def to_garage_out(garage: Garage) -> GarageOut:
    lat, lng = garage.get_lat_lng()

    return GarageOut(
        id=garage.id,
        name=garage.name,
        lat=lat,
        lng=lng,
        phone_number=garage.phone_number,
        max_spots=garage.max_spots,
        has_valet=garage.has_valet,
        occupancy=None, 
        
    )
    

def build_garage_response(
    rows,
    car_count: list[CarCountOut] | None = None,
    occupancy_data: list[dict] | None = None
) -> list[GarageWithPricesOut]:

    garages_dict = {}

    # occupancy map
    if occupancy_data is not None:
        occupancy_map = {
            item["ParkingLocation"].strip().lower(): item["occupancy_level"]
            for item in occupancy_data
        }
    else:
        occupancy_map = {}

    # freespace map
    if car_count is not None:
        car_count_map = {
            item.name.strip().lower(): item.car_count
            for item in car_count
        }
    else:
        car_count_map = {}

    for row in rows:
        garage_id = row["id"]
        garage_name_raw = row["name"]
        garage_name = garage_name_raw.strip().lower()

        current_car_count = car_count_map.get(garage_name, 0)

        free_spaces = max(
            row["max_spots"] - current_car_count,
            0
        )

        # create garage once
        if garage_id not in garages_dict:
            garages_dict[garage_id] = {
                "id": row["id"],
                "name": row["name"],
                "lat": row["lat"],
                "lng": row["lng"],
                "phone_number": row["phone_number"],
                "max_spots": row["max_spots"],
                "has_valet": row["has_valet"],
                "freespace": free_spaces,
                "pricing": [],
                "occupancy": occupancy_map.get(garage_name, 0.0),
            }

        # add pricing if exists
        if row["pricing_id"] is not None:
            garages_dict[garage_id]["pricing"].append(
                GaragePriceOut(
                    id=row["pricing_id"],
                    pricing_type=row["pricing_type"].lower(),
                    price=row["price"],
                    max_cap=row["max_cap"],
                )
            )

    return [
        GarageWithPricesOut(**garage_data)
        for garage_data in garages_dict.values()
    ]    
def build_garages_response_orm(
    garages: list[Garage],
    active_sessions: list[GarageActiveSessionsOut] | None = None,
    car_count: list[CarCountOut] | None = None,
    occupancy_data: list[dict] | None = None
) -> list[GarageWithPricesOut]:

    result = []

    # map garage name -> detected car count
    freespace_map = {}

    if car_count:
        freespace_map = {
            item.name.strip().lower(): item.car_count
            for item in car_count
        }

    # map garage id -> active sessions count
    active_sessions_map = {}

    if active_sessions:
        active_sessions_map = {
            item.garage_id: len(item.sessions)
            for item in active_sessions
        }

    for garage in garages:
        lat, lng = garage.get_lat_lng()

        pricing = [
            GaragePriceOut(
                id=p.id,
                pricing_type=p.pricing_type.value,
                price=p.price,
                max_cap=p.max_cap,
            )
            for p in garage.pricing
        ]

        garage_name_key = garage.name.strip().lower()

        current_car_count = freespace_map.get(
            garage_name_key,
            0
        )

        active_sessions_count = active_sessions_map.get(
            garage.id,
            0
        )

        free_spaces = max(
            garage.max_spots
            - current_car_count
            - active_sessions_count,
            0
        )

        result.append(
            GarageWithPricesOut(
                id=garage.id,
                name=garage.name,
                lat=lat,
                lng=lng,
                phone_number=garage.phone_number,
                max_spots=garage.max_spots,
                has_valet=garage.has_valet,
                freespace=free_spaces,
                pricing=pricing,
            )
        )

    return result

async def retrieve_occupancy_prediction(ParkingLocation: str,date_time:datetime) -> dict:
    now = datetime.now(ZoneInfo("Africa/Cairo"))
    if not date_time:
        now_egypt = datetime.now(ZoneInfo("Africa/Cairo"))
        day = now_egypt.strftime("%A")
        is_special_day = 1 if day in ["Friday", "Saturday"] else 0
    else:
        now_egypt = date_time
        day = now_egypt.strftime("%A")
        is_special_day = 1 if day in ["Friday", "Saturday"] else 0
    if now_egypt < now:
        raise HTTPException(status_code=400, detail="Time Must be in the Future")

    payload = {
            "ParkingLocation": ParkingLocation,
            "TrafficConditionNearby": random.choice(["low","average" ,"high"]),
            "QueueLength": random.randint(0, 15),
            "IsSpecialDay": is_special_day,
            "Hour": now_egypt.hour,
            "day": day
        }

    # ✅ Async request
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            AI_URL + "cars/availability/",
            json=payload
        )
        response.raise_for_status()
        return response.json()
    
    
async def retrieve_freespace_path(
    garage_names: list[str]
) -> list[CarCountOut]:

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            AI_URL + "cars/garages/freespace",
            json=garage_names,
        )

        response.raise_for_status()

        data = response.json()

        return [
            CarCountOut(
                name=item["garage_name"],
                car_count=item["result"]["car_count"],
            )
            for item in data
            if item.get("result") is not None
        ]
        
async def count_available_spaces(car_count: dict,garage: Garage) -> int:
    # ✅ Assuming detection_result has a list of detected cars
    detected_car_count = car_count.get("car_count", [])
    max_spots = garage.max_spots
    available_spaces = max(0, int(max_spots) - int(detected_car_count))
    return available_spaces if available_spaces <= max_spots else max_spots






# @router.get("/garages/all", response_model=list[GarageWithPricesOut])
# async def all_garages(
#     db: AsyncSession = Depends(get_db),
#     # current_user = Depends(get_current_user),
# ):
#     result = await fetch_all_garages(db)
#     occupancy_data = await retrieve_occupancy_prediction([str(item.name) for item in result])
#     return build_garages_response_orm(result, occupancy_data)