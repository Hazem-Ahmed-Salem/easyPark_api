from fastapi import APIRouter, Depends,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.session import get_db
from src.domain.sessions.services import add_parking_session, cancel_parking_session, end_parking_session, fetch_my_parking_sessions, fetch_my_parking_sessions_active, fetch_my_parking_sessions_history, fetch_my_parking_sessions_reserved, reserve_parking_session
from src.domain.auth.dependencies.current_user import get_current_user
from src.models.session import ParkingSession
from src.models.user import User
from src.schemas.parking_session import ParkingSessionRefund, ParkingSessionOut, ParkingSessionReserveRequest, ParkingSessionStartRequest



router = APIRouter(prefix="/api/v1/sessions", tags=["Parking Session"])

@router.post("/start", status_code=status.HTTP_201_CREATED,response_model=ParkingSessionOut)
async def start_parking_session(
    session_data: ParkingSessionStartRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = await add_parking_session(session_data, db, current_user)
    return session

@router.post("/end", status_code=status.HTTP_200_OK,response_model=ParkingSession)
async def terminate_parking_session(
    session_id: str = Query(..., description="ID of the parking session to end"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = await end_parking_session(session_id, db, current_user)
    return session

@router.post("/reserve", status_code=status.HTTP_201_CREATED,response_model=ParkingSessionOut)
async def reserve_parking_session_endpoint(
    session_data: ParkingSessionReserveRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):  
    session = await reserve_parking_session(session_data, db, current_user)
    return session



@router.delete("/cancel", status_code=status.HTTP_200_OK,response_model=ParkingSessionRefund)
async def cancel_parking_session_endpoint(
    session_id: str = Query(..., description="ID of the parking session to cancel"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Implementation for canceling a parking session
    return await cancel_parking_session(session_id, db, current_user)


@router.get("/me", status_code=status.HTTP_200_OK,response_model=list[ParkingSessionOut])
async def get_my_parking_sessions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sessions = await fetch_my_parking_sessions(db, current_user)    
    return sessions

@router.get("/me/history", status_code=status.HTTP_200_OK,response_model=list[ParkingSessionOut])
async def get_my_parking_sessions_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sessions = await fetch_my_parking_sessions_history(db, current_user)    
    return sessions


@router.get("/me/reserved", status_code=status.HTTP_200_OK,response_model=list[ParkingSessionOut])
async def get_my_parking_sessions_reserved(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await fetch_my_parking_sessions_reserved(db, current_user)

@router.get("/me/active", status_code=status.HTTP_200_OK,response_model=list[ParkingSessionOut])
async def get_my_parking_sessions_active(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sessions = await fetch_my_parking_sessions_active(db, current_user)      
    return sessions



