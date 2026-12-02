from fastapi import  HTTPException, status  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select,delete, update
from src.domain.garage.services import fetch_garage_by_id
from src.domain.sessions.utils import build_parking_session_out, build_parking_session_out_monthly
from src.models.session import ParkingSession, SessionStatus, Type
from src.models.user import User
from src.models.wallet import Wallet, WalletReferenceType, WalletTransaction
from src.models.car import Car
from src.models.garage import GaragePricing
from src.schemas.car import CarResponse
from src.schemas.car import CarResponse
from src.schemas.parking_session import MonthlySubscriptionOut, MonthlySubscriptionRequest, ParkingSessionReserveRequest, ParkingSessionStartRequest
import uuid
from datetime import datetime, timedelta, timezone
import math



async def subscribe_monthly_parking_session(
    session_data: MonthlySubscriptionRequest,
    db: AsyncSession,
    current_user: User
):
    # 1. Convert IDs
    try:
        car_id = uuid.UUID(session_data.car_id)
        garage_id = uuid.UUID(session_data.garage_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid UUID format"
        )

    # 2. Validate car ownership
    car_result = await db.execute(
        select(Car).where(
            Car.id == car_id,
            Car.owner_id == current_user.id
        )
    )
    car = car_result.scalar_one_or_none()

    if not car:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Car not found or not owned by user"
        )

    # 3. Prevent active monthly subscription
    existing_result = await db.execute(
        select(ParkingSession).where(
            ParkingSession.car_id == car_id,
            ParkingSession.type == Type.MONTHLY,
            ParkingSession.status == SessionStatus.ACTIVE,
            ParkingSession.garage_id ==garage_id,
        )
    )
    if existing_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Car already has an active monthly subscription for the same garage:{garage_id}"
        )

    # 4. Get pricing
    pricing_result = await db.execute(
        select(GaragePricing).where(
            GaragePricing.garage_id == garage_id,
            GaragePricing.pricing_type == Type.MONTHLY
        )
    )
    pricing = pricing_result.scalar_one_or_none()

    if not pricing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Monthly subscription not supported in this garage"
        )

    total_price = pricing.price

    # 5. Get wallet
    wallet_result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = wallet_result.scalar_one_or_none()

    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )

    if wallet.balance < total_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient balance"
        )

    # 🔥 6. Handle start time properly
    now = datetime.now(timezone.utc)

    if session_data.start_time:
        start_time = session_data.start_time

        # Convert naive datetime to UTC-aware datetime
        if start_time.tzinfo is None:
            start_time = start_time.replace(tzinfo=timezone.utc)

        if start_time < now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="start_time cannot be in the past"
            )
    else:
        start_time = now

    end_time = start_time + timedelta(days=30)

    # 7. Create session
    new_session = ParkingSession(
        user_id=current_user.id,
        car_id=car_id,
        garage_id=garage_id,
        type=Type.MONTHLY,
        status=SessionStatus.ACTIVE,
        start_time=start_time,
        end_time=end_time,
        total_price=total_price,
        upfront=total_price,
        remaining_price=0,
    )

    db.add(new_session)
    await db.flush()

    # 8. Deduct wallet
    wallet.balance -= total_price

    tx = WalletTransaction(
        wallet_id=wallet.id,
        amount=total_price,
        type="DEBIT",
        reference_type="PARKING_SESSION",
        reference_id=new_session.id,
    )
    db.add(tx)

    # 9. Commit
    await db.commit()
    await db.refresh(new_session)

    return build_parking_session_out_monthly(new_session, car)

async def get_monthly_subscriptions(
    db: AsyncSession,
    current_user: User
) -> list[MonthlySubscriptionOut]:

    query = await db.execute(
        select(ParkingSession).where(
            ParkingSession.user_id == current_user.id,
            ParkingSession.type == Type.MONTHLY
        ).order_by(ParkingSession.start_time.desc())
    )
    sessions = query.scalars().all()

    if not sessions:
        return []

    # fetch cars in one query
    car_ids = [s.car_id for s in sessions]

    car_query = await db.execute(
        select(Car).where(Car.id.in_(car_ids))
    )
    cars = car_query.scalars().all()

    car_map = {car.id: car for car in cars}

    return [
        build_parking_session_out_monthly(session, car_map[session.car_id])
        for session in sessions
        if session.car_id in car_map
    ]
    
async def cancel_monthly_subscription(
    session_id: str,
    db: AsyncSession,
    current_user: User
):
    # 1. Validate UUID
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid session ID"
        )

    # 2. Fetch subscription
    query = await db.execute(
        select(ParkingSession).where(
            ParkingSession.id == session_uuid,
            ParkingSession.user_id == current_user.id,
            ParkingSession.type == Type.MONTHLY,
            ParkingSession.status == SessionStatus.ACTIVE
        )
    )
    session = query.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active monthly subscription not found"
        )

    now = datetime.now(timezone.utc)

    # 3. Get wallet
    wallet_result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = wallet_result.scalar_one()

    # 4. Refund logic
    # 👉 Only refund if NOT started yet
    if session.start_time > now:
        refund_amount = session.total_price or 0

        if refund_amount > 0:
            wallet.balance += refund_amount

            refund_tx = WalletTransaction(
                wallet_id=wallet.id,
                amount=refund_amount,
                type="CREDIT",
                reference_type="PARKING_SESSION",
                reference_id=session.id,
            )
            db.add(refund_tx)

    # 5. Cancel subscription
    session.status = SessionStatus.CANCELED
    session.end_time = now

    # 6. Save
    await db.commit()
    await db.refresh(session)

    return session