from fastapi import APIRouter, Depends, HTTPException,Query  #background_tasks
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
from src.db.session import get_db
from src.domain.auth.dependencies.current_user import get_current_user
from src.domain.chatbot.services import get_chatbot_response
from src.domain.garage.services import fetch_garage_by_id , fetch_all_garages, fetch_nearby_garages, search_garages
from src.domain.garage.utils import build_garage_response, build_garages_response_orm, count_available_spaces, retrieve_freespace_path, retrieve_occupancy_prediction, to_garage_out
from src.schemas.chatbot import ChatbotRequest, ChatbotResponse


router = APIRouter(prefix="/api/v1/chatbot", tags=["Chatbot"])

@router.post("/send_message", response_model=ChatbotResponse)
async def send_message(
    message:ChatbotRequest,
    # current_user = Depends(get_current_user), 
    db: AsyncSession = Depends(get_db)
):
    garages = await fetch_all_garages(db)
    garage_list = [garage.name for garage in garages]
    
    response = await get_chatbot_response(message.message, garage_list)

    return ChatbotResponse(
        intent=response.get("intent",""),
        response=response.get("response","")
    )