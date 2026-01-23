"""Main FastAPI application entry point."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from .database import init_db
from .monday.webhook_handler import router as monday_router
from .youtube.router import router as youtube_router
from .email.gmail_client import check_for_replies
from .utils.logging import setup_logging, logger


scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    # Startup
    setup_logging()
    logger.info("Starting GOODSTONE Order Automation")
    init_db()

    # Schedule email reply checking every 3 minutes
    scheduler.add_job(check_for_replies, "interval", minutes=3)
    scheduler.start()
    logger.info("Email polling scheduler started")

    yield

    # Shutdown
    scheduler.shutdown()
    logger.info("Application shutdown complete")


app = FastAPI(
    title="GOODSTONE Order Automation",
    description="Automated shipping workflow for GOODSTONE orders",
    version="1.0.0",
    lifespan=lifespan,
)

# Mount static files
static_path = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_path), name="static")

# Include routers
app.include_router(monday_router, prefix="/webhooks", tags=["webhooks"])
app.include_router(youtube_router, tags=["youtube"])


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "goodstone-order-automation"}


# Note: Root "/" is now handled by youtube_router for the landing page
