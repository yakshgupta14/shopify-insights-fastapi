from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, JSON, DateTime, Float, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.session import Base

class Brand(Base):
    __tablename__ = "brands"
    id = Column(Integer, primary_key=True, index=True)
    domain = Column(String(255), unique=True, index=True, nullable=False)
    brand_name = Column(String(255), nullable=True)
    about = Column(Text, nullable=True)
    contact_emails = Column(Text, nullable=True)  # comma-separated
    contact_phones = Column(Text, nullable=True)  # comma-separated
    social_handles = Column(JSON, nullable=True)
    important_links = Column(JSON, nullable=True)
    meta = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    products = relationship("Product", back_populates="brand", cascade="all, delete-orphan")
    faqs = relationship("FAQ", back_populates="brand", cascade="all, delete-orphan")
    policies = relationship("Policy", back_populates="brand", cascade="all, delete-orphan")

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    brand_id = Column(Integer, ForeignKey("brands.id"), nullable=False)
    title = Column(String(512), nullable=False)
    handle = Column(String(512), nullable=True, index=True)
    url = Column(String(1024), nullable=True)
    price = Column(Float, nullable=True)
    compare_at_price = Column(Float, nullable=True)
    tags = Column(Text, nullable=True)
    images = Column(JSON, nullable=True)
    variants = Column(JSON, nullable=True)
    is_hero = Column(Boolean, default=False)

    brand = relationship("Brand", back_populates="products")

class FAQ(Base):
    __tablename__ = "faqs"
    id = Column(Integer, primary_key=True, index=True)
    brand_id = Column(Integer, ForeignKey("brands.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    source_url = Column(String(1024), nullable=True)
    brand = relationship("Brand", back_populates="faqs")

class Policy(Base):
    __tablename__ = "policies"
    id = Column(Integer, primary_key=True, index=True)
    brand_id = Column(Integer, ForeignKey("brands.id"), nullable=False)
    policy_type = Column(String(128), nullable=False)  # privacy, refund, return, shipping, terms
    url = Column(String(1024), nullable=True)
    content = Column(Text, nullable=True)
    brand = relationship("Brand", back_populates="policies")

    __table_args__ = (UniqueConstraint("brand_id", "policy_type", name="uix_brand_policy_type"),)
