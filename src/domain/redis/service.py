# services/cache_service.py
import json
from src.core.redis import redis_client

class CacheService:

    @staticmethod
    async def get(key: str):
        data = await redis_client.get(key)
        return json.loads(data) if data else None

    
    @staticmethod
    async def set(key: str, value, ttl: int = 60):
        await redis_client.set(
            key,
            json.dumps(value),
            ex=ttl
        )
    @staticmethod
    async def set_always(key: str, value):
        await redis_client.set(key, json.dumps(value))

    @staticmethod
    async def delete(key: str):
        await redis_client.delete(key)

    @staticmethod
    async def exists(key: str) -> bool:
        return await redis_client.exists(key) > 0
    
    @staticmethod
    async def expire(key:str,ttl:int =60):
        await redis_client.expire(key, ttl)