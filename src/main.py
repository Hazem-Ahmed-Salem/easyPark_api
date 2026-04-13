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
app.include_router(map_router)
app.include_router(profile_router)
app.include_router(cars_router)


@app.get("/health", tags=["Health"])
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok"}
