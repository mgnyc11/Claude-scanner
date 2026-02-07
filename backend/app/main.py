"""
Stock Market Scanner - FastAPI Application
=============================================

CANSLIM + Minervini methodology stock scanner with daily automated scans.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .api.routes import router
from .scheduler import start_scheduler, stop_scheduler
from .services.tiingo import tiingo_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("scanner.log"),
    ],
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("Starting Stock Market Scanner...")
    start_scheduler()
    yield
    logger.info("Shutting down...")
    stop_scheduler()
    await tiingo_client.close()


app = FastAPI(
    title="Stock Market Scanner",
    description="CANSLIM + Minervini stock screening with daily automated scans",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(router)

# Serve React build if it exists
frontend_build = Path(__file__).parent.parent.parent / "frontend" / "build"
if frontend_build.exists():
    app.mount("/", StaticFiles(directory=str(frontend_build), html=True), name="frontend")
