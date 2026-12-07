"""Live Local Dashboard statistics queried directly from SQLite (never fabricated)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import BARRIER_TYPES, CATEGORIES, settings
from app.database import get_db
from app.models import AccessibilityReport, CorrectionFlag, Region, Solution

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def get_dashboard_stats(
    country_code: str = Query(default=settings.DEFAULT_COUNTRY),
    db: Session = Depends(get_db),
):
    code = country_code.upper()
    published_filter = (
        AccessibilityReport.country_code == code,
        AccessibilityReport.moderation_status == "published",
    )

    total_published = db.query(func.count(AccessibilityReport.id)).filter(*published_filter).scalar() or 0
    total_pending = (
        db.query(func.count(AccessibilityReport.id))
        .filter(
            AccessibilityReport.country_code == code,
            AccessibilityReport.moderation_status == "pending_review",
        )
        .scalar()
        or 0
    )
    verified_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.verification_status == "verified")
        .scalar()
        or 0
    )
    unverified_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.verification_status == "unverified")
        .scalar()
        or 0
    )
    resolved_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.report_status == "resolved")
        .scalar()
        or 0
    )
    in_progress_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.report_status == "in_progress")
        .scalar()
        or 0
    )
    open_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.report_status == "open")
        .scalar()
        or 0
    )
    total_solutions = (
        db.query(func.count(Solution.id)).filter(Solution.country_code == code).scalar() or 0
    )
    open_flags = (
        db.query(func.count(CorrectionFlag.id))
        .join(AccessibilityReport, CorrectionFlag.report_id == AccessibilityReport.id)
        .filter(AccessibilityReport.country_code == code, CorrectionFlag.status == "open")
        .scalar()
        or 0
    )

    # Real breakdown across all regions of Kyrgyzstan
    regions = (
        db.query(Region)
        .filter(Region.country_code == code)
        .order_by(Region.sort_order.asc())
        .all()
    )
    region_counts = dict(
        db.query(AccessibilityReport.region_id, func.count(AccessibilityReport.id))
        .filter(*published_filter)
        .group_by(AccessibilityReport.region_id)
        .all()
    )
    region_verified = dict(
        db.query(AccessibilityReport.region_id, func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.verification_status == "verified")
        .group_by(AccessibilityReport.region_id)
        .all()
    )

    by_region = [
        {
            "id": r.id,
            "ky": r.name_ky,
            "ru": r.name_ru,
            "en": r.name_en,
            "total": region_counts.get(r.id, 0),
            "verified": region_verified.get(r.id, 0),
        }
        for r in regions
    ]

    # Real breakdown across all 5 categories
    cat_counts = dict(
        db.query(AccessibilityReport.category, func.count(AccessibilityReport.id))
        .filter(*published_filter)
        .group_by(AccessibilityReport.category)
        .all()
    )
    by_category = [
        {
            "id": c["id"],
            "ky": c["ky"],
            "ru": c["ru"],
            "en": c["en"],
            "total": cat_counts.get(c["id"], 0),
        }
        for c in CATEGORIES
    ]

    # Real breakdown across barrier types
    barrier_counts = dict(
        db.query(AccessibilityReport.barrier_type, func.count(AccessibilityReport.id))
        .filter(*published_filter)
        .group_by(AccessibilityReport.barrier_type)
        .all()
    )
    by_barrier = [
        {
            "id": b["id"],
            "ky": b["ky"],
            "ru": b["ru"],
            "en": b["en"],
            "total": barrier_counts.get(b["id"], 0),
        }
        for b in BARRIER_TYPES
    ]

    return {
        "country_code": code,
        "summary": {
            "total_published": total_published,
            "pending_review": total_pending,
            "verified": verified_count,
            "unverified": unverified_count,
            "open": open_count,
            "in_progress": in_progress_count,
            "resolved": resolved_count,
            "solutions_count": total_solutions,
            "open_flags": open_flags,
        },
        "by_region": by_region,
        "by_category": by_category,
        "by_barrier": by_barrier,
    }
