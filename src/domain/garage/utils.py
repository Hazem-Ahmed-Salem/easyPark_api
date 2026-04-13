
from src.models.garage import Garage
from src.schemas.garage import GarageOut


def to_garage_out(garage: Garage) -> GarageOut:
    lat, lng = garage.get_lat_lng()

    return GarageOut(
        id=garage.id,
        name=garage.name,
        latitude=lat,
        longitude=lng,
        phone_number=garage.phone_number,
        max_spots=garage.max_spots,
        has_valet=garage.has_valet,
        
    )
    
