from fastapi import  HTTPException, status,Depends#background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select,delete, update
from src.db.session import get_db
from src.domain.garage.services import fetch_garage_by_id
from src.domain.sessions.utils import build_parking_session_out
from src.models.session import ParkingSession, SessionStatus, Type
from src.models.user import User
from src.models.wallet import Wallet, WalletReferenceType, WalletTransaction
from src.models.car import Car
from src.models.garage import GaragePricing, Garage
from src.schemas.parking_session import GarageActiveSessionsOut,ActiveParkingSessionOut,ParkingSessionRefund, ParkingSessionReserveRequest, ParkingSessionStartRequest,ParkingSessionOut
import uuid
from datetime import datetime, timedelta, timezone
import math
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.orm import selectinload


async def fetch_all_active_sessions(
    db: AsyncSession,
) -> list[GarageActiveSessionsOut]:

    now = datetime.now(timezone.utc) + timedelta(hours=1)

    query = await db.execute(
        select(ParkingSession, Garage)
        .join(Garage, ParkingSession.garage_id == Garage.id)
        .where(
            ParkingSession.status == SessionStatus.ACTIVE,
            ParkingSession.start_time <= now,
        )
        .order_by(ParkingSession.start_time.desc())
    )

    rows = query.all()

    grouped_sessions = {}

    for session, garage in rows:
        garage_id = str(garage.id)

        if garage_id not in grouped_sessions:
            grouped_sessions[garage_id] = {
                "garage_id": garage.id,
                "garage_name": garage.name,
                "sessions": [],
            }

        grouped_sessions[garage_id]["sessions"].append(
            ActiveParkingSessionOut.model_validate(session)
        )

    return [
        GarageActiveSessionsOut(**data)
        for data in grouped_sessions.values()
    ]

async def add_parking_session(
    session_data: ParkingSessionStartRequest,
    db: AsyncSession,
    current_user: User
):    
    now = datetime.now(timezone.utc)
    # 1. Validate session type
    if session_data.session_type == Type.MONTHLY  :
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Monthly sessions are not supported in this endpoint"
        )

    
    try:
        car_id = uuid.UUID(session_data.car_id)
        garage_id = uuid.UUID(session_data.garage_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid UUID format"
        )

    # 3. Get garage
    await fetch_garage_by_id(db, str(garage_id))

    # 4. Check car ownership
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

    # 5. Prevent active session
    active_sessions = (await db.execute(select(ParkingSession)
        .where(
            ParkingSession.car_id == car_id,
            ParkingSession.status == SessionStatus.ACTIVE
        )
        .order_by(ParkingSession.created_at.desc())
    )).scalars().all()

    if len(active_sessions) > 1:
        keep_session = active_sessions[0]

        for session in active_sessions[1:]:
            session.status = SessionStatus.CANCELED

        await db.commit()

        active_session = keep_session
    else:
        active_session = active_sessions[0] if active_sessions else None
    if active_session:
        if active_session.start_time > now:
            raise HTTPException(
                status_code=400,
                detail="Car already has a reserved session"
            )
        elapsed = now - active_session.start_time

        # ✅ HOURLY rule → 24h
        if active_session.type == Type.HOURLY and elapsed >= timedelta(hours=24):
            await auto_end_session(active_session,db, current_user)

        elif active_session.type == Type.DAILY and elapsed >= timedelta(days=30):
            await auto_end_session(active_session,db,  current_user)

        else:
            raise HTTPException(
                status_code=400,
                detail="Car already has an active parking session"
            )
    
    # 6. Get pricing
    pricing_result = await db.execute(
        select(GaragePricing).where(
            GaragePricing.garage_id == garage_id,
            GaragePricing.pricing_type == session_data.session_type,
            GaragePricing.is_active
        )
    )
    pricing = pricing_result.scalar_one_or_none()

    if not pricing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{session_data.session_type.value} not supported in this garage"
        )
    
    start_time = now
    
    # 7. Calculate total price
    if session_data.session_type == Type.HOURLY:
        if not session_data.expected_hours:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="expected_hours is required for hourly sessions"
            )
        end_time = start_time + timedelta(hours=session_data.expected_hours)
        total_price = pricing.price * session_data.expected_hours

    elif session_data.session_type == Type.DAILY:
        if not session_data.expected_days:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="expected_hours is required for daily sessions"
            )
        end_time = start_time + timedelta(days=session_data.expected_days)
        total_price = pricing.price * session_data.expected_days

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported session type"
        )

    # 8. Calculate upfront (50%)
    upfront_amount = int(total_price * 0.5)

    # 9. Get wallet
    wallet_result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = wallet_result.scalar_one_or_none()

    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )

    if wallet.balance < upfront_amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient balance"
        )

    # 🔥 10. Apply changes
    wallet.balance -= upfront_amount

    tx = WalletTransaction(
        wallet_id=wallet.id,
        amount=upfront_amount,
        type="debit",
        reference_id=uuid.uuid4(),
        reference_type=WalletReferenceType.PARKING_SESSION,
        description="Parking session start (50% upfront)"
    )
    db.add(tx)

    new_session = ParkingSession(
        user_id=current_user.id,
        car_id=car_id,
        garage_id=garage_id,
        type=session_data.session_type,
        status=SessionStatus.ACTIVE,
        start_time=datetime.now(timezone.utc),
        end_time=end_time,
        total_price=total_price,  # locked estimate
        upfront=upfront_amount,
        remaining_price=(total_price-upfront_amount)
    )
    db.add(new_session)

    await db.commit()
    await db.refresh(new_session)

    return build_parking_session_out(new_session, car,expected_hours=session_data.expected_hours, expected_days=session_data.expected_days) 

async def end_parking_session(
    session_id: str,
    db: AsyncSession,
    current_user: User
):
    now = datetime.now(timezone.utc)
    # 1. Get active session
    query = await db.execute(
        select(ParkingSession).where(
            ParkingSession.id == uuid.UUID(session_id),
            ParkingSession.user_id == current_user.id
        )
    )
    session = query.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active parking session not found"
        )
    if session.status != SessionStatus.ACTIVE:
        raise HTTPException(400, "Session already ended")
    
    if session.start_time > now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Session has not started yet. You must cancel it instead of ending it."
        )

    # 2. Set end time
    now = datetime.now(timezone.utc)
    session.end_time = now

    # 3. Calculate duration
    duration_seconds = (now - session.start_time).total_seconds()

    # 4. Get pricing
    pricing_result = await db.execute(
        select(GaragePricing).where(
            GaragePricing.garage_id == session.garage_id,
            GaragePricing.pricing_type == session.type
        )
    )
    pricing = pricing_result.scalar_one()

    # 5. Calculate actual total price
    if session.type == Type.HOURLY:
        actual_units = math.ceil(duration_seconds / 3600)
        actual_total_price = actual_units * pricing.price

    elif session.type == Type.DAILY:
        actual_units = math.ceil(duration_seconds / (3600 * 24))
        actual_total_price = actual_units * pricing.price

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported session type"
        )

    # 6. Financial calculation
    already_paid = session.upfront or 0
    net_amount = actual_total_price - already_paid

    # 7. Get wallet
    wallet_result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = wallet_result.scalar_one()

    # 8. Apply charge OR refund
    if net_amount > 0:
        # 🔻 Charge remaining
        wallet.balance -= net_amount

        tx = WalletTransaction(
            wallet_id=wallet.id,
            amount=net_amount,
            type="DEBIT",
            reference_type="PARKING_SESSION",
            reference_id=session.id,
        )
        db.add(tx)

        session.remaining_price = net_amount

    elif net_amount < 0:
        # 🔺 Refund extra paid
        refund_amount = abs(net_amount)

        wallet.balance += refund_amount

        refund_tx = WalletTransaction(
            wallet_id=wallet.id,
            amount=refund_amount,
            type="CREDIT",
            reference_type="PARKING_SESSION",
            reference_id=session.id,
        )
        db.add(refund_tx)

        session.remaining_price = 0
        session.refund_amount = refund_amount

    else:
        # exact payment
        session.remaining_price = 0

    # 9. Update session
    session.total_price = actual_total_price
    session.status = SessionStatus.COMPLETED
    flag_modified(session, "status")
    print("Before commit:", session.status)
    # 10. Save
    await db.commit()
    await db.refresh(session)
    print("After refresh:", session.status)
    return session

async def auto_end_session(
    session: ParkingSession,
    db: AsyncSession,
    current_user: User
) -> ParkingSession:

    now = datetime.now(timezone.utc)

    # 1. Validate state
    if session.status != SessionStatus.ACTIVE:
        raise HTTPException(400, "Session already ended")

    if session.start_time > now:
        raise HTTPException(
            status_code=400,
            detail="Session has not started yet. Cancel it instead."
        )

    # 2. Set end time
    session.end_time = now

    # 3. Calculate duration
    duration_seconds = (now - session.start_time).total_seconds()

    # 4. Get pricing (needed)
    pricing_result = await db.execute(
        select(GaragePricing).where(
            GaragePricing.garage_id == session.garage_id,
            GaragePricing.pricing_type == session.type
        )
    )
    pricing = pricing_result.scalar_one()

    # 5. Calculate actual total price
    if session.type == Type.HOURLY:
        actual_units = math.ceil(duration_seconds / 3600)
    elif session.type == Type.DAILY:
        actual_units = math.ceil(duration_seconds / (3600 * 24))
    else:
        raise HTTPException(400, "Unsupported session type")

    actual_total_price = actual_units * pricing.price

    # 6. Financial calculation
    already_paid = session.upfront or 0
    net_amount = actual_total_price - already_paid

    # 7. Get wallet
    wallet_result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = wallet_result.scalar_one()

    # 8. Apply charge or refund
    if net_amount > 0:
        # Charge remaining
        wallet.balance -= net_amount

        db.add(WalletTransaction(
            wallet_id=wallet.id,
            amount=net_amount,
            type="DEBIT",
            reference_type="PARKING_SESSION",
            reference_id=session.id,
        ))

        session.remaining_price = net_amount

    elif net_amount < 0:
        # Refund extra
        refund_amount = abs(net_amount)

        wallet.balance += refund_amount

        db.add(WalletTransaction(
            wallet_id=wallet.id,
            amount=refund_amount,
            type="CREDIT",
            reference_type="PARKING_SESSION",
            reference_id=session.id,
        ))

        session.remaining_price = 0
        session.refund_amount = refund_amount

    else:
        # Exact payment
        session.remaining_price = 0

    # 9. Final updates
    session.total_price = actual_total_price
    session.status = SessionStatus.COMPLETED

    # 10. Flush ONLY (no commit here)
    await db.flush()

    return session

async def reserve_parking_session(
    session_data: ParkingSessionReserveRequest,
    db: AsyncSession,
    current_user: User,
) -> ParkingSessionOut:
    # 1. Validate times
    now = datetime.now(timezone.utc)
    min_start_time = now + timedelta(minutes=15)
    min_duration = timedelta(hours=1)

    # Convert naive datetime to UTC
    start_time = session_data.start_time
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=timezone.utc)

    if start_time < min_start_time:
        raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Reservation must be at least 15 minutes ahead"
    )

    if session_data.end_time <= session_data.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_time must be after start_time"
        )
    
    if session_data.end_time - session_data.start_time < min_duration:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Session duration must be at least 1 hour"
        )

    # 2. Convert IDs
    try:
        car_id = uuid.UUID(session_data.car_id)
        garage_id = uuid.UUID(session_data.garage_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid UUID format"
        )

    # 3. Validate car ownership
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

    # 4. Prevent overlapping reservations (important)
    overlap_result = await db.execute(
        select(ParkingSession).where(
            ParkingSession.car_id == car_id,
            ParkingSession.status == SessionStatus.ACTIVE,
            ParkingSession.start_time < session_data.end_time,
            ParkingSession.end_time > session_data.start_time,
        )
    )
    if overlap_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Car already has a conflicting session"
        )

    # 5. Get pricing
    pricing_result = await db.execute(
        select(GaragePricing).where(
            GaragePricing.garage_id == garage_id,
            GaragePricing.pricing_type == session_data.session_type,
            GaragePricing.is_active
        )
    )
    pricing = pricing_result.scalar_one_or_none()

    if not pricing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{session_data.session_type.value} not supported in this garage"
        )

    # 6. Calculate duration
    duration_seconds = (session_data.end_time - session_data.start_time).total_seconds()

    if session_data.session_type == Type.HOURLY:
        units = math.ceil(duration_seconds / 3600)
        total_price = units * pricing.price

    elif session_data.session_type == Type.DAILY:
        units = math.ceil(duration_seconds / (3600 * 24))
        total_price = units * pricing.price

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported session type"
        )

    # 7. Calculate upfront (50%)
    upfront_amount = int(total_price * 0.5)

    # 8. Get wallet
    wallet_result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = wallet_result.scalar_one_or_none()

    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )

    if wallet.balance < upfront_amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient balance"
        )

    # 9. Create session first (for reference_id)
    new_session = ParkingSession(
        user_id=current_user.id,
        car_id=car_id,
        garage_id=garage_id,
        type=session_data.session_type,
        status=SessionStatus.ACTIVE,
        start_time=session_data.start_time,
        end_time=session_data.end_time,
        total_price=total_price,
        upfront=upfront_amount,
        remaining_price=total_price - upfront_amount,
    )

    db.add(new_session)
    await db.flush()  # 🔥 get session.id before transaction

    # 10. Deduct wallet
    wallet.balance -= upfront_amount

    tx = WalletTransaction(
        wallet_id=wallet.id,
        amount=upfront_amount,
        type="DEBIT",
        reference_type="PARKING_SESSION",
        reference_id=new_session.id,
    )
    db.add(tx)

    # 11. Commit
    await db.commit()
    await db.refresh(new_session)

    return build_parking_session_out(
        session=new_session,
        car=car,
        expected_hours=units if session_data.session_type == Type.HOURLY else None,
        expected_days=units if session_data.session_type == Type.DAILY else None,
        )

async def fetch_my_parking_sessions(
    db: AsyncSession,
    current_user: User
):
    query = await db.execute(
        select(ParkingSession).where(
            ParkingSession.user_id == current_user.id
        ).order_by(ParkingSession.start_time.desc())
    )
    sessions = query.scalars().all()

    result = []
    for session in sessions:
        car_result = await db.execute(
            select(Car).where(Car.id == session.car_id)
        )
        car = car_result.scalar_one()

        result.append(build_parking_session_out(session, car))

    return result

async def fetch_my_parking_sessions_history(
    db: AsyncSession,
    current_user: User
):
    query = await db.execute(
        select(ParkingSession).where(
            ParkingSession.user_id == current_user.id,
            ParkingSession.status != SessionStatus.ACTIVE
        ).order_by(ParkingSession.start_time.desc())
    )
    sessions = query.scalars().all()

    result = []
    for session in sessions:
        car_result = await db.execute(
            select(Car).where(Car.id == session.car_id)
        )
        car = car_result.scalar_one()

        result.append(build_parking_session_out(session, car))

    return result

async def fetch_my_parking_sessions_active(
    db: AsyncSession,
    current_user: User
):
    now = datetime.now(timezone.utc)

    query = await db.execute(
        select(ParkingSession).where(
            ParkingSession.user_id == current_user.id,
            ParkingSession.status == SessionStatus.ACTIVE,
            ParkingSession.start_time <= now  
        ).order_by(ParkingSession.start_time.desc())
    )
    sessions = query.scalars().all()

    result = []
    for session in sessions:
        car_result = await db.execute(
            select(Car).where(Car.id == session.car_id)
        )
        car = car_result.scalar_one()

        result.append(build_parking_session_out(session, car))
    

    return result

async def fetch_my_parking_sessions_reserved(
    db: AsyncSession,
    current_user: User
):
    now = datetime.now(timezone.utc)
    query = await db.execute(
        select(ParkingSession).where(
            ParkingSession.user_id == current_user.id,
            ParkingSession.status == SessionStatus.ACTIVE,
            ParkingSession.start_time > now
        ).order_by(ParkingSession.start_time.desc())
    )
    sessions = query.scalars().all()

    result = []
    for session in sessions:
        car_result = await db.execute(
            select(Car).where(Car.id == session.car_id)
        )
        car = car_result.scalar_one()

        result.append(build_parking_session_out(session, car))

    return result

async def cancel_parking_session(
    session_id: str,
    db: AsyncSession,
    current_user: User
) -> ParkingSessionRefund:
    # 1. Get active session
    query = await db.execute(
        select(ParkingSession).where(
            ParkingSession.id == uuid.UUID(session_id),
            ParkingSession.user_id == current_user.id,
            ParkingSession.status == SessionStatus.ACTIVE
        )
    )
    session = query.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active parking session not found"
        )

    # 2. Check if session already started
    now = datetime.now(timezone.utc)

    if now >= session.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel a session that has already started"
        )

    # 3. (Optional but recommended) refund upfront if exists
    refund_tx = None
    if session.upfront and session.upfront > 0:
        wallet_result = await db.execute(
            select(Wallet).where(Wallet.user_id == current_user.id)
        )
        wallet = wallet_result.scalar_one()

        wallet.balance += session.upfront

        refund_tx = WalletTransaction(
            wallet_id=wallet.id,
            amount=session.upfront,
            type="CREDIT",
            reference_type="PARKING_SESSION",
            reference_id=session.id,
        )
        db.add(refund_tx)

    # Cancel session
    session.status = SessionStatus.CANCELED

    await db.commit()

    # ✅ Return based on case
    if refund_tx:
        return ParkingSessionRefund(
            message ="Refund has been successfully added to your wallet",
            amount=refund_tx.amount,
            wallet_id=str(refund_tx.wallet_id)
        )
    else:
        return ParkingSessionRefund(
            message="Refund has been successfully added to your wallet",
            amount=0,
            wallet_id= None
        )