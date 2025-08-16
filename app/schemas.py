from pydantic import BaseModel, HttpUrl, Field
from typing import List, Optional, Dict, Any

class Product(BaseModel):
    title: str
    handle: Optional[str] = None
    url: Optional[str] = None
    price: Optional[float] = None
    compare_at_price: Optional[float] = Field(default=None, alias="compareAtPrice")
    tags: Optional[List[str]] = None
    images: Optional[List[str]] = None
    variants: Optional[list] = None
    is_hero: bool = False

class FAQ(BaseModel):
    question: str
    answer: Optional[str] = None
    source_url: Optional[str] = None

class Policy(BaseModel):
    policy_type: str
    url: Optional[str] = None
    content: Optional[str] = None

class BrandContext(BaseModel):
    domain: str
    brand_name: Optional[str] = None
    about: Optional[str] = None
    contact_emails: List[str] = []
    contact_phones: List[str] = []
    social_handles: Dict[str, str] = {}
    important_links: Dict[str, str] = {}
    hero_products: List[Product] = []
    product_catalog: List[Product] = []
    policies: List[Policy] = []
    faqs: List[FAQ] = []
    meta: Dict[str, Any] = {}

class InsightsRequest(BaseModel):
    website_url: HttpUrl
    include_competitors: bool = False
