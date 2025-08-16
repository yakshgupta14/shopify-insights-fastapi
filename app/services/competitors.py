import asyncio
from typing import List, Tuple
from urllib.parse import urlparse
import httpx
from app.config import settings
from app.services.collector import StoreCollector
from app.schemas import BrandContext

SERP_ENDPOINT = "https://serpapi.com/search.json"

async def _search_serpapi(query: str, api_key: str, hl: str = "en") -> list[str]:
    params = {"engine": "google", "q": query, "api_key": api_key, "hl": hl}
    async with httpx.AsyncClient(timeout=settings.REQUEST_TIMEOUT_SECONDS) as client:
        r = await client.get(SERP_ENDPOINT, params=params)
        r.raise_for_status()
        data = r.json()
    urls = []
    for item in (data.get("organic_results") or []):
        link = item.get("link")
        if not link: 
            continue
        try:
            netloc = urlparse(link).netloc
            if netloc and netloc not in urls:
                urls.append(netloc)
        except Exception:
            continue
    return urls

def _looks_like_store(domain: str) -> bool:
    import re
    if re.search(r"(facebook|instagram|pinterest|youtube|x\.com|twitter|amazon|flipkart|walmart|etsy)", domain):
        return False
    return True

async def find_competitor_domains(base_domain: str, api_key: str | None, limit: int = 5) -> List[str]:
    if not api_key:
        return []
    queries = [
        f"competitors of {base_domain}",
        f"sites like {base_domain}",
        f"similar brands to {base_domain}",
        f"related:{base_domain}"
    ]
    seen = []
    for q in queries:
        try:
            results = await _search_serpapi(q, api_key)
        except Exception:
            continue
        for d in results:
            if d not in seen and _looks_like_store(d) and d != base_domain:
                seen.append(d)
        if len(seen) >= limit:
            break
    return seen[:limit]

async def scrape_competitors(domains: List[str]) -> List[Tuple[str, BrandContext | None, str | None]]:
    out = []
    async def _work(domain: str):
        url = "https://" + domain
        sc = StoreCollector(url)
        try:
            bc = await sc.gather()
            out.append((domain, bc, None))
        except Exception as e:
            out.append((domain, None, str(e)))
        finally:
            await sc.close()
    tasks = [asyncio.create_task(_work(d)) for d in domains]
    await asyncio.gather(*tasks)
    return out
