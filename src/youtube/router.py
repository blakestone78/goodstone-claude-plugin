"""YouTube research page routes."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from .research import get_jewelry_research


router = APIRouter()
templates = Jinja2Templates(directory="src/templates")


@router.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    """Render the landing page with YouTube Research button."""
    return templates.TemplateResponse(
        "landing.html",
        {"request": request}
    )


@router.get("/research", response_class=HTMLResponse)
async def research_page(request: Request):
    """Run YouTube research and render results."""
    results = get_jewelry_research()

    return templates.TemplateResponse(
        "results.html",
        {
            "request": request,
            "videos": results["videos"],
            "insights": results["insights"],
            "suggestions": results["suggestions"],
            "total_searched": results["total_searched"],
        }
    )
