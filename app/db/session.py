from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

Base = declarative_base()

def make_engine():
    if settings.DATABASE_URL:
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, future=True)
    else:
        engine = create_engine("sqlite:///./insights.db", pool_pre_ping=True, future=True)
    return engine

engine = make_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
