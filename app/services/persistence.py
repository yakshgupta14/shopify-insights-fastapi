from sqlalchemy.orm import Session
from app.db import models
from app.schemas import BrandContext

def save_brand_context(db: Session, bc: BrandContext) -> models.Brand:
    brand = db.query(models.Brand).filter(models.Brand.domain == bc.domain).first()
    if not brand:
        brand = models.Brand(domain=bc.domain)
        db.add(brand)

    brand.brand_name = bc.brand_name
    brand.about = bc.about
    brand.contact_emails = ",".join(bc.contact_emails or [])
    brand.contact_phones = ",".join(bc.contact_phones or [])
    brand.social_handles = bc.social_handles
    brand.important_links = bc.important_links
    brand.meta = bc.meta

    brand.products.clear()
    brand.faqs.clear()
    brand.policies.clear()

    for p in bc.product_catalog:
        brand.products.append(models.Product(
            title=p.title, handle=p.handle, url=p.url, price=p.price,
            compare_at_price=p.compare_at_price, tags=",".join(p.tags or []),
            images=p.images, variants=p.variants, is_hero=p.is_hero
        ))
    urls_in_catalog = set([p.url for p in bc.product_catalog if p.url])
    for hp in bc.hero_products:
        if hp.url not in urls_in_catalog:
            brand.products.append(models.Product(
                title=hp.title, handle=hp.handle, url=hp.url, price=hp.price,
                compare_at_price=hp.compare_at_price, tags=",".join(hp.tags or []),
                images=hp.images, variants=hp.variants, is_hero=True
            ))

    for pol in bc.policies:
        brand.policies.append(models.Policy(policy_type=pol.policy_type, url=pol.url, content=pol.content))

    for f in bc.faqs:
        brand.faqs.append(models.FAQ(question=f.question, answer=f.answer, source_url=f.source_url))

    db.add(brand)
    db.commit()
    db.refresh(brand)
    return brand
