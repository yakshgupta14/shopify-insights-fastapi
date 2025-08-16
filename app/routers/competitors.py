from fastapi import APIRouter, Query
from pydantic import HttpUrl
from urllib.parse import urlparse
from app.config import settings
from app.services.competitors import find_competitor_domains, scrape_competitors
from app.schemas import BrandContext

router = APIRouter(prefix="/api", tags=["competitors"])

@router.get("/competitors", response_model=list[BrandContext])
async def competitors(website_url: HttpUrl, max_competitors: int = Query(default=3, ge=1, le=10)):
    base_domain = urlparse(str(website_url)).netloc
    domains = await find_competitor_domains(base_domain, api_key=settings.SERPAPI_API_KEY, limit=max_competitors)
    if not domains:
        return []
    results = await scrape_competitors(domains)
    return [bc for (_d, bc, err) in results if bc]
