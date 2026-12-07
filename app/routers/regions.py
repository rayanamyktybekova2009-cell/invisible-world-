"""Countries, regions, and localized metadata endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config import BARRIER_TYPES, CATEGORIES, FLAG_REASONS, VENUE_TYPES, settings
from app.database import get_db
from app.models import Country, Region
from app.schemas import CountryOut, RegionOut

router = APIRouter(prefix="/api", tags=["regions"])


@router.get("/countries", response_model=list[CountryOut])
def list_countries(db: Session = Depends(get_db)):
    rows = db.query(Country).filter(Country.is_active.is_(True)).all()
    return [
        CountryOut(
            code=c.code,
            name_ky=c.name_ky,
            name_ru=c.name_ru,
            name_en=c.name_en,
            center_lat=c.center_lat,
            center_lng=c.center_lng,
            default_zoom=c.default_zoom,
            is_active=c.is_active,
        )
        for c in rows
    ]


@router.get("/regions", response_model=list[RegionOut])
def list_regions(
    country_code: str = Query(default=settings.DEFAULT_COUNTRY),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Region)
        .filter(Region.country_code == country_code.upper())
        .order_by(Region.sort_order.asc())
        .all()
    )
    return [
        RegionOut(
            id=r.id,
            country_code=r.country_code,
            name_ky=r.name_ky,
            name_ru=r.name_ru,
            name_en=r.name_en,
            center_lat=r.center_lat,
            center_lng=r.center_lng,
            zoom=r.zoom,
        )
        for r in rows
    ]


@router.get("/meta")
def get_platform_meta(db: Session = Depends(get_db)):
    regions = (
        db.query(Region)
        .filter(Region.country_code == settings.DEFAULT_COUNTRY)
        .order_by(Region.sort_order.asc())
        .all()
    )
    return {
        "default_country": settings.DEFAULT_COUNTRY,
        "default_language": settings.DEFAULT_LANGUAGE,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "categories": CATEGORIES,
        "barrier_types": BARRIER_TYPES,
        "venue_types": VENUE_TYPES,
        "flag_reasons": FLAG_REASONS,
        "regions": [
            {
                "id": r.id,
                "country_code": r.country_code,
                "ky": r.name_ky,
                "ru": r.name_ru,
                "en": r.name_en,
                "lat": r.center_lat,
                "lng": r.center_lng,
                "zoom": r.zoom,
            }
            for r in regions
        ],
    }
