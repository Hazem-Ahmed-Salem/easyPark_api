"""EasyPark — FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from src.api.v1.auth import router as auth_router
from src.api.v1.map import router as map_router
from src.api.v1.profile import router as profile_router
from src.api.v1.cars import router as cars_router
from src.api.v1.garages import router as garage_router
from src.api.v1.garage_pricing import router as garage_pricing_router
from src.api.v1.credit_card import router as credit_card_router 
from src.api.v1.wallet import router as wallet_router
from src.api.v1.parking_session import router as parking_session_router 
from src.api.v1.month_sub import router as month_sub_router
from src.api.v1.chatbot import router as chatbot_router
from src.website.routes.ai import router as website_router
 

 

from src.db.session import engine, create_db_and_tables
from src.core.redis import redis_client


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    await create_db_and_tables()
    await redis_client.ping()
    yield
    # Dispose connection pool on shutdown
    await engine.dispose()
    await redis_client.close()



app = FastAPI(
    title="EasyPark API",
    version="0.1.0",
    description="Smart parking management platform",
    lifespan=lifespan,
)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.mount(
    "/static",
    StaticFiles(directory="src/website/static"),
    name="static"
)

# ── Middleware ──────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(map_router)
app.include_router(cars_router)
# app.include_router(garage_router)
# app.include_router(garage_pricing_router)
app.include_router(credit_card_router)
app.include_router(wallet_router)
app.include_router(parking_session_router)
app.include_router(month_sub_router)
app.include_router(chatbot_router)
app.include_router(website_router)

@app.get("/health", tags=["Health"])
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok"}
