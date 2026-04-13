
import re
from src.models.car import Car 
from src.schemas.car import CarResponse 


async def to_car_response(car: Car):
    """Convert Car model to CarResponse schema."""
    plate = normalize_plate(car.plate)
    return CarResponse(
        id=str(car.id),
        owner_id=str(car.owner_id),
        brand=car.brand,
        model=car.model,
        year=car.year,
        color=car.color,
        plate=plate,
        plate_region=car.plate_region,
        photo=car.photo,
        created_at=car.created_at,
        updated_at=car.updated_at
    )
    

def normalize_plate(plate: str) -> str:
    if not plate:
        raise ValueError("Plate cannot be empty")

    # ❌ Reject English letters
    if re.search(r"[A-Za-z]", plate):
        raise ValueError("Only Arabic letters and numbers are allowed")

    # 1️⃣ Keep only Arabic letters + digits
    cleaned = re.sub(r"[^0-9\u0600-\u06FF]", "", plate)

    if not cleaned:
        raise ValueError("Invalid plate format")

    # 2️⃣ Extract numbers and letters
    numbers = "".join(re.findall(r"\d", cleaned))
    letters = "".join(re.findall(r"[^\d]", cleaned))

    # 3️⃣ Format cases

    # ✅ Numbers only
    if numbers and not letters:
        return numbers

    # ✅ Letters only
    if letters and not numbers:
        return " ".join(list(letters))

    # ✅ Mixed
    return f"{numbers} {' '.join(list(letters))}"    

    