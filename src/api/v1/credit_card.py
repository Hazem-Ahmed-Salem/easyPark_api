from fastapi import APIRouter, Depends, Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.session import get_db
from src.domain.credit_card.service import get_my_credit_cards, add_credit_card,delete_credit_card
from src.domain.auth.dependencies.current_user import get_current_user
from src.schemas.credit_card import CreditCardAddRequest
from src.models.user import User

router = APIRouter(prefix="/api/v1/credit_cards", tags=["Credit Cards"])


@router.post("/add")
async def add_credit_card_endpoint(
    data: CreditCardAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    
    return await add_credit_card(data, db, current_user.id)



@router.get("/me")
async def get_my_credit_cards_endpoint(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await get_my_credit_cards(db, current_user.id)
    
@router.delete("/delete/{card_id}")
async def delete_credit_card_endpoint(
    card_id: str ,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await delete_credit_card(card_id, db, current_user.id)