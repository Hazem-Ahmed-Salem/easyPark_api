from fastapi import APIRouter, Depends,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.session import get_db
from src.domain.monthly_sub.services import cancel_monthly_subscription, get_monthly_subscriptions, subscribe_monthly_parking_session
from src.domain.sessions.services import add_parking_session, cancel_parking_session, end_parking_session, fetch_my_parking_sessions, fetch_my_parking_sessions_active, fetch_my_parking_sessions_reserved, reserve_parking_session
from src.domain.auth.dependencies.current_user import get_current_user
from src.models.session import ParkingSession
from src.models.user import User
from src.schemas.parking_session import MonthlySubscriptionOut, MonthlySubscriptionRequest, ParkingSessionOut, ParkingSessionReserveRequest, ParkingSessionStartRequest



router = APIRouter(prefix="/api/v1/monthly", tags=["Monthly Subscription"])


@router.post("/subscribe", status_code=status.HTTP_201_CREATED,response_model=MonthlySubscriptionOut)
async def reserve_monthly_parking_session_endpoint(
    session_data: MonthlySubscriptionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = await subscribe_monthly_parking_session(session_data, db, current_user)
    return session

@router.get("/me", status_code=status.HTTP_200_OK,response_model=list[MonthlySubscriptionOut])
async def get_my_monthly_subscriptions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sessions = await get_monthly_subscriptions(db, current_user)      
    return sessions

@router.delete("/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_monthly_subscription_endpoint(
    session_id: str = Query(..., description="ID of the monthly subscription to cancel"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await cancel_monthly_subscription(session_id, db, current_user)