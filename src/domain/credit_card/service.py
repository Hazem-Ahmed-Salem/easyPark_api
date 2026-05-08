from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.domain.credit_card.utils import is_valid_credit_card, map_credit_cards
from src.domain.garage.utils import to_garage_out
from src.models.credit_card import CreditCard
from src.models.garage import Garage, GarageStatus,GaragePricing
from src.models.user import User
from src.schemas.credit_card import CreditCardResponse
from src.schemas.garage import GarageCreate
from src.domain.garage.repo import get_nearby_garages
from sqlalchemy import select,and_,or_
from sqlalchemy.orm import selectinload
from src.domain.auth.utils import _hash_token


async def add_credit_card(data, db: AsyncSession, user_id) -> CreditCardResponse:
    
    if not is_valid_credit_card(data):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid credit card details")
    hashed_cvv = _hash_token(data.cvv)  
    
    credit_card = CreditCard(
        user_id=user_id,
        card_holder_name= data.card_holder_name,
        card_number=data.card_number,
        exp_month=data.exp_month,
        exp_year=data.exp_year,
        hashed_cvv=hashed_cvv,
    )

    db.add(credit_card)
    await db.commit()
    await db.refresh(credit_card)

    return map_credit_cards([credit_card])[0]

async def get_my_credit_cards(db: AsyncSession, user_id) -> list[CreditCardResponse]:
    stmt = select(CreditCard).where(CreditCard.user_id == user_id)
    result = await db.execute(stmt)
    credit_cards = result.scalars().all()
    return map_credit_cards(credit_cards)


async def delete_credit_card(card_id: str, db: AsyncSession, user_id) :
    stmt = select(CreditCard).where(
        and_(
            CreditCard.id == card_id,
            CreditCard.user_id == user_id
        )
    )
    result = await db.execute(stmt)
    credit_card = result.scalar_one_or_none()

    if not credit_card:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credit card not found")

    await db.delete(credit_card)
    await db.commit()
    return {"detail": "Credit card deleted successfully"}