"""
Stock Market Scanner - FastAPI Application
=============================================

CANSLIM + Minervini methodology stock scanner with daily automated scans.
"""

import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .api.routes import router
from .config import settings
from .services.tiingo import tiingo_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info(f"Starting Stock Market Scanner (env={settings.deploy_env})...")

    # Only use APScheduler for local development.
    # On Cloud Run, Cloud Scheduler hits POST /api/scan/run instead.
    if not settings.is_cloud:
        from .scheduler import start_scheduler, stop_scheduler
        start_scheduler()

    yield

    logger.info("Shutting down...")
    if not settings.is_cloud:
        from .scheduler import stop_scheduler
        stop_scheduler()
    await tiingo_client.close()


app = FastAPI(
    title="Stock Market Scanner",
    description="CANSLIM + Minervini stock screening with daily automated scans",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow all origins on Cloud Run (served from same domain),
# restrict to dev servers locally
allowed_origins = ["*"] if settings.is_cloud else [
    "http://localhost:3000",
    "http://localhost:5173",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(router)

# Serve React build as static files.
# In the Docker image, frontend is built into /app/frontend/build
# Locally, it may be at ../frontend/build relative to backend/
for candidate in [
    Path("/app/frontend/build"),
    Path(__file__).parent.parent.parent / "frontend" / "build",
]:
    if candidate.exists():
        app.mount("/", StaticFiles(directory=str(candidate), html=True), name="frontend")
        logger.info(f"Serving frontend from {candidate}")
        break
