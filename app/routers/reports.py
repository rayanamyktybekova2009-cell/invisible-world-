"""Public accessibility report submission, filtering, and incorrect-information flagging."""
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import VALID_BARRIER_IDS, VALID_CATEGORY_IDS, VALID_FLAG_REASONS, settings
from app.database import get_db
from app.models import AccessibilityReport, CorrectionFlag, Region
from app.privacy import sanitize_text, save_verified_image
from app.schemas import FlagCreateIn, ReportCreateResponse, ReportPublicOut

router = APIRouter(prefix="/api/reports", tags=["reports"])


def serialize_report(
    report: AccessibilityReport,
    open_flags_count: int = 0,
    include_unapproved_photo: bool = False,
) -> ReportPublicOut:
    image_url = None
    if report.image_filename:
        if include_unapproved_photo or (
            report.moderation_status == "published" and report.photo_approved and report.photo_permission
        ):
            image_url = f"/api/media/{report.image_filename}"

    return ReportPublicOut(
        id=report.id,
        reference_code=report.reference_code,
        country_code=report.country_code,
        region_id=report.region_id,
        place_name=report.place_name,
        address_hint=report.address_hint,
        latitude=report.latitude,
        longitude=report.longitude,
        category=report.category,
        barrier_type=report.barrier_type,
        description=report.description,
        language=report.language,
        image_url=image_url,
        moderation_status=report.moderation_status,
        verification_status=report.verification_status,
        report_status=report.report_status,
        moderator_note=report.moderator_note or "",
        open_flags_count=open_flags_count,
        created_at=report.created_at,
        reviewed_at=report.reviewed_at,
    )


@router.get("", response_model=list[ReportPublicOut])
def list_public_reports(
    country_code: str = Query(default=settings.DEFAULT_COUNTRY),
    region_id: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    barrier_type: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    report_status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return ONLY moderator-approved published reports for the public map and feed."""
    query = db.query(AccessibilityReport).filter(
        AccessibilityReport.country_code == country_code.upper(),
        AccessibilityReport.moderation_status == "published",
    )
    if region_id:
        query = query.filter(AccessibilityReport.region_id == region_id)
    if category:
        query = query.filter(AccessibilityReport.category == category)
    if barrier_type:
        query = query.filter(AccessibilityReport.barrier_type == barrier_type)
    if verification_status:
        query = query.filter(AccessibilityReport.verification_status == verification_status)
    if report_status:
        query = query.filter(AccessibilityReport.report_status == report_status)

    reports = query.order_by(AccessibilityReport.created_at.desc()).all()
    if not reports:
        return []

    report_ids = [r.id for r in reports]
    flag_counts = dict(
        db.query(CorrectionFlag.report_id, func.count(CorrectionFlag.id))
        .filter(
            CorrectionFlag.report_id.in_(report_ids),
            CorrectionFlag.status == "open",
        )
        .group_by(CorrectionFlag.report_id)
        .all()
    )

    return [serialize_report(r, open_flags_count=flag_counts.get(r.id, 0)) for r in reports]


@router.post("", response_model=ReportCreateResponse, status_code=201)
async def create_report(
    region_id: str = Form(...),
    place_name: str = Form(..., min_length=2, max_length=160),
    address_hint: str = Form(default="", max_length=220),
    latitude: float = Form(...),
    longitude: float = Form(...),
    category: str = Form(...),
    barrier_type: str = Form(...),
    description: str = Form(..., min_length=8, max_length=2000),
    language: str = Form(default="ky"),
    no_personal_info_confirmed: bool = Form(...),
    photo_permission: bool = Form(default=False),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
):
    """Submit a new accessibility barrier report into the pre-publication review queue."""
    if not no_personal_info_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Please confirm that the report does not include personal information.",
        )

    region = db.get(Region, region_id)
    if not region:
        raise HTTPException(status_code=400, detail="Selected region is not supported.")

    if category not in VALID_CATEGORY_IDS:
        raise HTTPException(status_code=400, detail="Invalid accessibility category.")

    if barrier_type not in VALID_BARRIER_IDS:
        raise HTTPException(status_code=400, detail="Invalid barrier type.")

    # Guardrail for Kyrgyzstan geographic bounds when country is KG
    if region.country_code == "KG" and not (39.0 <= latitude <= 43.5 and 69.0 <= longitude <= 80.5):
        raise HTTPException(
            status_code=400,
            detail="Coordinates must lie within the Kyrgyz Republic.",
        )

    clean_place, pii_place = sanitize_text(place_name)
    clean_addr, pii_addr = sanitize_text(address_hint)
    clean_desc, pii_desc = sanitize_text(description)
    pii_redacted = pii_place or pii_addr or pii_desc

    saved_filename: str | None = None
    has_file = image is not None and bool(image.filename)
    if has_file:
        saved_filename = await save_verified_image(image, photo_permission=photo_permission)

    lang = language if language in {"ky", "ru", "en"} else "ky"

    # Generate sequential reference code per country (e.g., KG-0001)
    next_num = (db.query(func.max(AccessibilityReport.id)).scalar() or 0) + 1
    ref_code = f"{region.country_code}-{next_num:04d}"

    report = AccessibilityReport(
        reference_code=ref_code,
        country_code=region.country_code,
        region_id=region.id,
        place_name=clean_place,
        address_hint=clean_addr,
        latitude=round(latitude, 6),
        longitude=round(longitude, 6),
        category=category,
        barrier_type=barrier_type,
        description=clean_desc,
        language=lang,
        image_filename=saved_filename,
        photo_permission=bool(photo_permission and saved_filename is not None),
        photo_approved=False,
        moderation_status="pending_review",
        verification_status="unverified",
        report_status="open",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return ReportCreateResponse(
        id=report.id,
        reference_code=report.reference_code,
        moderation_status=report.moderation_status,
        verification_status=report.verification_status,
        pii_redacted=pii_redacted,
        message_ky=(
            f"Билдирүүңүз ({report.reference_code}) кабыл алынды жана жарыяланардан мурун "
            "модерациядан өтөт. Жеке маалыматтар жарыяланбайт."
        ),
        message_ru=(
            f"Ваше сообщение ({report.reference_code}) принято и направлено на проверку перед публикацией. "
            "Личные данные не публикуются."
        ),
        message_en=(
            f"Your report ({report.reference_code}) was submitted for review before public display. "
            "Personal information is never published."
        ),
    )


@router.get("/track/{reference_code}")
def track_report_status(reference_code: str, db: Session = Depends(get_db)):
    """Let a submitter check the moderation/verification status of a report by reference code."""
    report = (
        db.query(AccessibilityReport)
        .filter(AccessibilityReport.reference_code == reference_code.strip().upper())
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Report code not found.")
    return {
        "reference_code": report.reference_code,
        "region_id": report.region_id,
        "category": report.category,
        "moderation_status": report.moderation_status,
        "verification_status": report.verification_status,
        "report_status": report.report_status,
        "created_at": report.created_at,
        "reviewed_at": report.reviewed_at,
    }


@router.post("/{report_id}/flags", status_code=201)
def report_incorrect_information(
    report_id: int,
    payload: FlagCreateIn,
    db: Session = Depends(get_db),
):
    """Allow anyone to flag inaccurate, outdated, or privacy-sensitive report information."""
    report = db.get(AccessibilityReport, report_id)
    if not report or report.moderation_status != "published":
        raise HTTPException(status_code=404, detail="Published report not found.")

    if payload.reason not in VALID_FLAG_REASONS:
        raise HTTPException(status_code=400, detail="Invalid correction reason.")

    clean_details, _ = sanitize_text(payload.details)
    flag = CorrectionFlag(
        report_id=report.id,
        reason=payload.reason,
        details=clean_details,
        status="open",
    )
    db.add(flag)
    db.commit()
    db.refresh(flag)

    return {
        "id": flag.id,
        "report_id": report.id,
        "reference_code": report.reference_code,
        "status": flag.status,
    }
