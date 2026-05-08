from src.models.car import Car
from src.schemas.car import CarResponse
from src.models.session import ParkingSession, SessionStatus
from src.schemas.parking_session import MonthlySubscriptionOut, ParkingSessionOut
from src.models.garage import Garage


from datetime import datetime, timezone

def build_parking_session_out(
    session: ParkingSession,
    car: Car,
    expected_hours: int | None = None,
    expected_days: int | None = None
) -> ParkingSessionOut: 

    now = datetime.now(timezone.utc)
    upfront = session.upfront if session.upfront is not None else 0
    remaining_price = session.remaining_price if session.remaining_price is not None else 0
    car.id = str(car.id) # Convert UUID to string for the response
    car.owner_id = str(car.owner_id)
    
    if session.status == SessionStatus.ACTIVE and session.start_time > now:
        display_status = "reserved"
    else:
        display_status = session.status

    return ParkingSessionOut(
        id=str(session.id),
        user_id=str(session.user_id),
        garage_id=str(session.garage_id),
        car=CarResponse.model_validate(car),
        status=display_status, 
        type=session.type,
        start_time=session.start_time,
        end_time=session.end_time,
        total_price=session.total_price,
        upfront=upfront,
        remaining_price=remaining_price,
        refund_amount=session.refund_amount,
        expected_hours=expected_hours,
        expected_days=expected_days,
    )


def build_parking_session_out_monthly(
    session: ParkingSession,
    car: Car,
    expected_hours: int | None = None,
    expected_days: int | None = None
) -> MonthlySubscriptionOut: 

    upfront = session.upfront if session.upfront is not None else 0
    car.id = str(car.id)  # Convert UUID to string for the response
    car.owner_id = str(car.owner_id)
    return MonthlySubscriptionOut(
        id=str(session.id),
        user_id=str(session.user_id),
        garage_id=str(session.garage_id),
        car=CarResponse.model_validate(car),
        status=session.status,
        type=session.type,
        start_time=session.start_time,
        end_time=session.end_time,
        total_price=session.total_price,
        upfront=upfront,
    )

