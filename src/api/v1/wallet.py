from fastapi import APIRouter, Depends,UploadFile,File, HTTPException, Request,status,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from src.db.session import get_db
from src.domain.credit_card.service import get_my_credit_cards, add_credit_card,delete_credit_card
from src.domain.wallet.services import add_balance_to_wallet, get_wallet_by_user, get_wallet_transactions
from src.models.user import User, UserRole, Profile
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.car.services import add_car, delete_car, fetch_my_cars, update_car
from src.schemas.credit_card import CreditCardAddRequest, CreditCardBuyRequest
from src.schemas.wallet import WalletAddBalanceResponse, WalletReadResponse, WalletAddBalanceRequest
import uuid


router = APIRouter(prefix="/api/v1/wallet", tags=["Wallet"])

@router.get("/me", response_model=WalletReadResponse)
async def read_my_wallet(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve the current user's wallet information.
    """
    return await get_wallet_by_user(db, current_user.id)


@router.post("/add-balance", response_model=WalletAddBalanceResponse)
async def add_balance(
    wallet_request:WalletAddBalanceRequest,
    credit_card: CreditCardBuyRequest   | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Add balance to the current user's wallet.
    """
    return await add_balance_to_wallet(db, current_user.id, wallet_request.amount, wallet_request.credit_card_id, credit_card)

@router.get("/history/transactions")
async def wallet_transaction_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await get_wallet_transactions(db, current_user.id) 