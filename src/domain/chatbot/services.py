from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.domain.garage.utils import AI_URL
from src.models.garage import Garage, GarageStatus,GaragePricing
from src.models.user import User
from src.schemas.garage import GarageCreate, GarageWithPricesOut
from src.domain.garage.repo import get_nearby_garages
from sqlalchemy import select,and_,or_
from sqlalchemy.orm import selectinload
import httpx
import asyncio


async def get_chatbot_response(message: str, garage_list: list[str]) -> dict:
    payload = {
        "user_input": message,
        "parking_list": garage_list
    }

    async with httpx.AsyncClient(timeout=50.0) as client:
        for attempt in range(3):  # retry once
            try:
                response = await client.post(
                    AI_URL + "chat/message",
                    json=payload
                )

                # ✅ handle non-200 manually
                if response.status_code != 200:
                    return {
                        "intent": "error",
                        "response": "AI service is currently unavailable. Please try again."
                    }

                return response.json()  # ✅ always dict

            except httpx.RequestError as e:
                print(f"[Attempt {attempt+1}] Request failed: {e}")
                await asyncio.sleep(1)

    # 🔴 final fallback
    return {
        "intent": "error",
        "response": "AI service timeout. Please try again."
    }    
