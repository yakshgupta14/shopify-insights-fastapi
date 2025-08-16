from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional

class Settings(BaseSettings):
    DATABASE_URL: Optional[str] = None
    PERSIST_TO_DB: bool = False
    REQUEST_TIMEOUT_SECONDS: int = 15
    MAX_CONCURRENCY: int = 5
    USER_AGENT: str = Field(default="Mozilla/5.0 (compatible; InsightsFetcherBot/1.0)")
    SERPAPI_API_KEY: Optional[str] = None
    class Config:
        env_file = ".env"

settings = Settings()
