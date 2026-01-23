"""Minimal FastAPI app for YouTube research only."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .youtube.router import router as youtube_router

app = FastAPI(
    title="Goodstone YouTube Research",
    description="YouTube content research for jewelry marketing",
    version="1.0.0",
)

# Mount static files
static_path = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_path), name="static")

# Include YouTube router
app.include_router(youtube_router, tags=["youtube"])


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "goodstone-youtube-research"}
