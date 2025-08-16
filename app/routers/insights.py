from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.schemas import InsightsRequest, BrandContext
from app.services.collector import StoreCollector
from app.db.session import SessionLocal, engine, Base
from app.config import settings
from app.services.persistence import save_brand_context

router = APIRouter(prefix="/api", tags=["insights"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

Base.metadata.create_all(bind=engine)

@router.post("/insights", response_model=BrandContext, responses={401: {"description": "Website not found / not Shopify"}, 500: {"description": "Internal error"}})
async def fetch_insights(payload: InsightsRequest, db: Session = Depends(get_db)):
    scraper = StoreCollector(payload.website_url)
    try:
        bc = await scraper.gather()
    except ValueError as ve:
        await scraper.close()
        raise HTTPException(status_code=401, detail=str(ve))
    except Exception:
        await scraper.close()
        raise HTTPException(status_code=500, detail="Internal error")
    finally:
        await scraper.close()

    if settings.PERSIST_TO_DB:
        save_brand_context(db, bc)

    return bc
