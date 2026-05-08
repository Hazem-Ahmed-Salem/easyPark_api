from fastapi import  HTTPException,UploadFile, Request,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select,delete, update
from sqlalchemy.orm import selectinload, outerjoin
from src.domain.car.utils import normalize_plate, to_car_response
from src.domain.credit_card.utils import is_valid_credit_card
from src.domain.profile.utils import to_profile_response
from src.models.credit_card import CreditCard
from src.models.user import User, Profile,OAuthAccount
from src.models.car import Car
from src.models.wallet import Wallet, WalletReferenceType, WalletReferenceType, WalletTransaction, WalletTransactionType, WalletTransactionType
from src.schemas.car import CarAddRequest
import uuid
import os

from src.schemas.credit_card import CreditCardBuyRequest
from src.schemas.wallet import WalletAddBalanceResponse, WalletInfo, WalletReadResponse



async def create_wallet_for_user(db: AsyncSession, user_id: uuid.UUID) -> None:
    wallet = Wallet(user_id=user_id)
    db.add(wallet)


async def get_wallet_by_user(db: AsyncSession, user_id: uuid.UUID) -> WalletReadResponse:
    result = await db.execute(
        select(Wallet).where(Wallet.user_id == user_id)
    )
    wallet = result.scalar_one_or_none()

    if not wallet:
        raise Exception("Wallet not found")

    return WalletReadResponse(
        id=str(wallet.id),
        user_id=str(wallet.user_id),
        balance=wallet.balance,
        currency=wallet.currency,
        updated_at=wallet.updated_at
    )
    
async def add_balance_to_wallet(
    db: AsyncSession,
    current_user_id: uuid.UUID,
    amount: int,
    credit_card_id: uuid.UUID | None = None,
    credit_card: CreditCardBuyRequest | None = None,
):
    # ✅ Validate amount
    if amount <= 0:
        raise HTTPException(400, "Invalid amount")

    # ✅ Validate input
    if not credit_card_id and not credit_card:
        raise HTTPException(400, "No credit card info provided")

    if credit_card:
        if not is_valid_credit_card(credit_card):
            raise HTTPException(400, "Invalid credit card information")

    elif credit_card_id:
        result = await db.execute(
            select(CreditCard).where(
                CreditCard.id == credit_card_id,
                CreditCard.user_id == current_user_id
            )
        )
        db_credit_card = result.scalar_one_or_none()

        if not db_credit_card:
            raise HTTPException(404, f"{credit_card_id} and {current_user_id}")

    # ✅ Get wallet
    result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user_id)
    )
    wallet = result.scalar_one_or_none()

    if not wallet:
        raise HTTPException(404, "Wallet not found")

    tx = WalletTransaction(
    wallet_id=wallet.id,
    amount=amount,
    type=WalletTransactionType.CREDIT,
    reference_type=WalletReferenceType.MANUAL,
    reference_id=uuid.uuid4(),
)

    wallet.balance += amount
    
    db.add(tx)
    db.add(wallet)

    await db.commit()  # ✅ this is your atomic boundary

    # Refresh AFTER commit
    await db.refresh(wallet)
    await db.refresh(tx)

    return WalletAddBalanceResponse(
        message="Balance added successfully",
        wallet=WalletInfo(
            id=str(wallet.id),
            balance=wallet.balance,
            currency=wallet.currency,
            updated_at=wallet.updated_at
        ),
        transaction_id=str(tx.id)
    )    


async def get_wallet_transactions(
    session: AsyncSession,
    current_user_id: uuid.UUID
):
    result = await session.execute(
        select(WalletTransaction)
        .join(Wallet, Wallet.id == WalletTransaction.wallet_id)
        .where(Wallet.user_id == current_user_id)
        .order_by(WalletTransaction.created_at.desc())
    )

    return result.scalars().all()


