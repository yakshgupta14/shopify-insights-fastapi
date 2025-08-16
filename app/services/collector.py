import re
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup
from pydantic import HttpUrl
from app.schemas import Product, FAQ, Policy, BrandContext
import logging
logger = logging.getLogger(__name__)
from app.config import settings

SHOPIFY_HINTS = [
    "cdn.shopify.com", "x-shopify-stage", "x-shopify-request-id", "shopify-section", "Shopify.theme"
]

COMMON_POLICY_PATHS = {
    "privacy": ["/policies/privacy-policy", "/pages/privacy-policy", "/privacy-policy"],
    "refund": ["/policies/refund-policy", "/pages/refund-policy", "/refund-policy", "/policies/refunds"],
    "return": ["/policies/return-policy", "/pages/return-policy", "/return-policy", "/returns"],
    "shipping": ["/policies/shipping-policy", "/pages/shipping-policy", "/shipping-policy"],
    "terms": ["/policies/terms-of-service", "/pages/terms-of-service", "/terms-of-service", "/terms"]
}

IMPORTANT_LINK_HINTS = {
    "order_tracking": ["track", "order tracking", "tracking"],
    "contact_us": ["contact", "support"],
    "blogs": ["blog"],
    "about": ["about", "our story"],
    "faq": ["faq", "faqs", "help"],
}

SOCIAL_DOMAINS = {
    "instagram.com": "instagram",
    "facebook.com": "facebook",
    "tiktok.com": "tiktok",
    "youtube.com": "youtube",
    "x.com": "twitter",
    "twitter.com": "twitter",
    "pinterest.com": "pinterest",
    "linkedin.com": "linkedin"
}

class StoreCollector:
    def __init__(self, base_url: str):
        self.base_url = self._normalize_base(base_url)
        self.client = httpx.AsyncClient(timeout=settings.REQUEST_TIMEOUT_SECONDS, headers={
            "User-Agent": settings.USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        })
        self.sem = asyncio.Semaphore(settings.MAX_CONCURRENCY)

    def _normalize_base(self, url: str) -> str:
        if not url.startswith("http"):
            url = "https://" + url
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}"

    async def close(self):
        await self.client.aclose()

    async def _get(self, url: str) -> Optional[httpx.Response]:
        async with self.sem:
            try:
                resp = await self.client.get(url, follow_redirects=True)
                return resp
            except Exception:
                return None

    async def is_shopify(self) -> bool:
        resp = await self._get(self.base_url)
        if not resp or resp.status_code >= 400:
            return False
        text = resp.text.lower()
        if any(hint in text for hint in [h.lower() for h in SHOPIFY_HINTS]):
            return True
        for k, v in resp.headers.items():
            if "shopify" in k.lower() or "shopify" in str(v).lower():
                return True
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup.find_all(["script", "link", "img"]):
            src = tag.get("src") or tag.get("href")
            if src and "cdn.shopify.com" in src:
                return True
        return False

    async def fetch_products(self) -> Tuple[List[Product], List[Product]]:
        catalog: List[Product] = []
        hero: List[Product] = []
        url = urljoin(self.base_url, "/products.json?limit=250")
        resp = await self._get_with_retry(url)
        if resp and resp.status_code == 200:
            data = resp.json()
            for p in data.get("products", []):
                catalog.append(self._product_from_shopify_json(p))
        home = await self._get_with_retry(self.base_url)
        if home and home.status_code == 200:
            soup = BeautifulSoup(home.text, "html.parser")
            anchors = soup.select('a[href*="/products/"]')
            seen = set()
            for a in anchors[:20]:
                href = a.get("href")
                if not href: 
                    continue
                full = urljoin(self.base_url, href)
                if full in seen: 
                    continue
                seen.add(full)
                title = (a.get("title") or a.get_text(strip=True)) or "Hero Product"
                hero.append(Product(title=title, url=full, is_hero=True))
        return catalog, hero

    def _product_from_shopify_json(self, p: Dict[str, Any]) -> Product:
        images = [img.get("src") for img in p.get("images", []) if img.get("src")]
        variants = p.get("variants", [])
        min_price = None
        cmp_price = None
        try:
            prices = [float(v.get("price")) for v in variants if v.get("price") is not None]
            min_price = min(prices) if prices else None
            cmp_prices = [float(v.get("compare_at_price")) for v in variants if v.get("compare_at_price")]
            cmp_price = min(cmp_prices) if cmp_prices else None
        except Exception:
            pass
        return Product(
            title=p.get("title") or "",
            handle=p.get("handle"),
            url=urljoin(self.base_url, f"/products/{p.get('handle')}") if p.get("handle") else None,
            price=min_price,
            compareAtPrice=cmp_price,
            tags=[t for t in p.get("tags", "").split(",") if t.strip()] if isinstance(p.get("tags"), str) else p.get("tags"),
            images=images,
            variants=variants,
            is_hero=False
        )

    async def fetch_policies(self) -> List[Policy]:
        found: List[Policy] = []
        for ptype, paths in {"privacy": ["/policies/privacy-policy", "/pages/privacy-policy", "/privacy-policy"],
                             "refund": ["/policies/refund-policy", "/pages/refund-policy", "/refund-policy", "/policies/refunds"],
                             "return": ["/policies/return-policy", "/pages/return-policy", "/return-policy", "/returns"],
                             "shipping": ["/policies/shipping-policy", "/pages/shipping-policy", "/shipping-policy"],
                             "terms": ["/policies/terms-of-service", "/pages/terms-of-service", "/terms-of-service", "/terms"]}.items():
            for path in paths:
                url = urljoin(self.base_url, path)
                resp = await self._get_with_retry(url)
                if resp and resp.status_code == 200 and len(resp.text) > 500:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    content = soup.get_text(separator=" ", strip=True)
                    found.append(Policy(policy_type=ptype, url=url, content=content[:10000]))
                    break
        return found

    async def fetch_faqs(self) -> List[FAQ]:
        faqs: List[FAQ] = []
        home = await self._get_with_retry(self.base_url)
        if home and home.status_code == 200:
            soup = BeautifulSoup(home.text, "html.parser")
            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    import json as _json
                    data = _json.loads(script.string or "{}")
                    if isinstance(data, dict) and data.get("@type") == "FAQPage":
                        for item in data.get("mainEntity", []):
                            q = item.get("name")
                            a = None
                            accepted = item.get("acceptedAnswer") or {}
                            if isinstance(accepted, dict):
                                a = accepted.get("text")
                            if q:
                                faqs.append(FAQ(question=q, answer=a, source_url=self.base_url))
                except Exception:
                    pass
        candidates = ["/pages/faq", "/pages/faqs", "/pages/help", "/pages/support", "/policies/faq", "/a/faq"]
        for c in candidates:
            url = urljoin(self.base_url, c)
            resp = await self._get_with_retry(url)
            if resp and resp.status_code == 200 and len(resp.text) > 400:
                soup = BeautifulSoup(resp.text, "html.parser")
                qa = self._extract_qas_from_html(soup)
                for q, a in qa[:100]:
                    faqs.append(FAQ(question=q, answer=a, source_url=url))
                if faqs:
                    break
        return faqs

    def _extract_qas_from_html(self, soup: BeautifulSoup):
        import re
        qas = []
        for h in soup.find_all(["h1","h2","h3","h4","h5","h6"]):
            txt = h.get_text(" ", strip=True)
            if txt.endswith("?") or re.search(r"\b(how|what|when|where|why|do|does|can)\b", txt.lower()):
                ans_parts = []
                sib = h.find_next_sibling()
                steps = 0
                while sib and steps < 6:
                    if sib.name in ["p","div","ul","ol"]:
                        ans_parts.append(sib.get_text(" ", strip=True))
                    sib = sib.find_next_sibling()
                    steps += 1
                qas.append((txt, " ".join(ans_parts)[:2000] if ans_parts else None))
        for det in soup.find_all("details"):
            summary = det.find("summary")
            if summary:
                q = summary.get_text(" ", strip=True)
                a = det.get_text(" ", strip=True).replace(q, "", 1).strip()
                if q:
                    qas.append((q, a[:2000] if a else None))
        return qas

    async def extract_contacts_socials_links_about(self):
        emails = []
        phones = []
        socials = {}
        links = {}
        brand_name = None
        about_text = None

        home = await self._get_with_retry(self.base_url)
        if not home or home.status_code >= 400:
            return emails, phones, socials, links, brand_name, about_text

        soup = BeautifulSoup(home.text, "html.parser")

        title = soup.find("title")
        if title:
            brand_name = title.get_text(strip=True).split("|")[0].strip()

        import re
        txt = soup.get_text(" ", strip=True)
        emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", txt)
        phones = re.findall(r"(?:\+\d{1,3}[- ]?)?\d{3,4}[- ]?\d{3}[- ]?\d{3,4}", txt)

        SOCIAL_DOMAINS = {
            "instagram.com": "instagram",
            "facebook.com": "facebook",
            "tiktok.com": "tiktok",
            "youtube.com": "youtube",
            "x.com": "twitter",
            "twitter.com": "twitter",
            "pinterest.com": "pinterest",
            "linkedin.com": "linkedin"
        }
        IMPORTANT_LINK_HINTS = {
            "order_tracking": ["track", "order tracking", "tracking"],
            "contact_us": ["contact", "support"],
            "blogs": ["blog"],
            "about": ["about", "our story"],
            "faq": ["faq", "faqs", "help"],
        }

        for a in soup.find_all("a", href=True):
            href = a["href"]
            for dom, key in SOCIAL_DOMAINS.items():
                if dom in href:
                    socials[key] = href

            text = (a.get_text(" ", strip=True) or "").lower()
            for k, hints in IMPORTANT_LINK_HINTS.items():
                if any(h in text for h in hints):
                    links[k] =  urljoin(self.base_url, href)

        about_candidates = ["/pages/about", "/pages/about-us", "/about", "/pages/our-story"]
        for c in about_candidates:
            url = urljoin(self.base_url, c)
            resp = await self._get_with_retry(url)
            if resp and resp.status_code == 200 and len(resp.text) > 300:
                ab_soup = BeautifulSoup(resp.text, "html.parser")
                about_text = ab_soup.get_text(" ", strip=True)[:2000]
                h1 = ab_soup.find("h1")
                if h1 and not brand_name:
                    brand_name = h1.get_text(strip=True)
                break

        # dedupe
        emails = list(dict.fromkeys(emails))
        phones = list(dict.fromkeys(phones))
        return emails, phones, socials, links, brand_name, about_text

    async def gather(self) -> BrandContext:
        if not await self.is_shopify():
            raise ValueError("Website does not appear to be a Shopify store or is unreachable.")
        catalog, hero = await self.fetch_products()
        emails, phones, socials, links, brand_name, about_text = await self.extract_contacts_socials_links_about()
        policies = await self.fetch_policies()
        faqs = await self.fetch_faqs()

        catalog_by_url = {p.url: p for p in catalog if p.url}
        dedup_hero = []
        for h in hero:
            if h.url and h.url in catalog_by_url:
                p = catalog_by_url[h.url]
                p.is_hero = True
            else:
                dedup_hero.append(h)

        bc = BrandContext(
            domain=urlparse(self.base_url).netloc,
            brand_name=brand_name,
            about=about_text,
            contact_emails=emails,
            contact_phones=phones,
            social_handles=socials,
            important_links=links,
            hero_products=[p for p in catalog if p.is_hero] + dedup_hero,
            product_catalog=catalog,
            policies=policies,
            faqs=faqs,
            meta={"source": "shopify_scraper", "base_url": self.base_url}
        )
        return bc
