# core/rate_limit_decorator.py

from functools import wraps
from fastapi import Request, HTTPException
from src.core.redis import redis_client


def rate_limit(limit: int = 5, window: int = 60):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 🔍 Extract request object
            request: Request = kwargs.get("request")

            if not request:
                # fallback: try to find it in args
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break

            if not request:
                raise RuntimeError("Request object is required for rate limiting")

            # 🧠 Identify client (IP-based)
            ip = request.client.host

            key = f"rate_limit:{func.__name__}:{ip}"

            # 🔥 Redis logic
            count = await redis_client.incr(key)

            if count == 1:
                await redis_client.expire(key, window)

            if count > limit:
                raise HTTPException(
                    status_code=429,
                    detail=f"Too many requests. Try again in {window} seconds."
                )

            return await func(*args, **kwargs)

        return wrapper
    return decorator