"""Password-protected moderation, verification, and correction-flag review endpoints."""
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import AccessibilityReport, CorrectionFlag
from app.privacy import delete_uploaded_image, sanitize_text
from app.routers.reports import serialize_report
from app.schemas import FlagOut, FlagResolutionIn, ModerationDecisionIn, ReportPublicOut

router = APIRouter(prefix="/api/moderation", tags=["moderation"])


def verify_moderator(x_moderator_password: str = Header(default="")) -> None:
    if not x_moderator_password or not secrets.compare_digest(
        x_moderator_password, settings.MODERATOR_PASSWORD
    ):
        raise HTTPException(status_code=401, detail="Invalid moderator password.")


@router.post("/verify")
def check_moderator_access(_: None = Depends(verify_moderator)):
    return {"authenticated": True}


@router.get("/reports", response_model=list[ReportPublicOut])
def list_all_reports_for_moderation(
    moderation_status: Optional[str] = Query(default=None),
    _: None = Depends(verify_moderator),
    db: Session = Depends(get_db),
):
    query = db.query(AccessibilityReport)
    if moderation_status:
        query = query.filter(AccessibilityReport.moderation_status == moderation_status)
    reports = query.order_by(AccessibilityReport.created_at.desc()).all()
    if not reports:
        return []

    ids = [r.id for r in reports]
    flag_counts = dict(
        db.query(CorrectionFlag.report_id, func.count(CorrectionFlag.id))
        .filter(CorrectionFlag.report_id.in_(ids), CorrectionFlag.status == "open")
        .group_by(CorrectionFlag.report_id)
        .all()
    )
    return [
        serialize_report(
            r,
            open_flags_count=flag_counts.get(r.id, 0),
            include_unapproved_photo=True,
        )
        for r in reports
    ]


@router.patch("/reports/{report_id}", response_model=ReportPublicOut)
def review_report(
    report_id: int,
    decision: ModerationDecisionIn,
    _: None = Depends(verify_moderator),
    db: Session = Depends(get_db),
):
    report = db.get(AccessibilityReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    report.moderation_status = decision.moderation_status
    report.verification_status = decision.verification_status
    report.report_status = decision.report_status

    clean_note, _ = sanitize_text(decision.moderator_note)
    report.moderator_note = clean_note
    report.reviewed_at = datetime.now(timezone.utc)

    if decision.strip_photo and report.image_filename:
        delete_uploaded_image(report.image_filename)
        report.image_filename = None
        report.photo_approved = False
        report.photo_permission = False
    elif decision.photo_approved is not None:
        # Never approve a photo if user did not grant explicit permission
        report.photo_approved = bool(decision.photo_approved and report.photo_permission)

    db.commit()
    db.refresh(report)

    open_flags = (
        db.query(func.count(CorrectionFlag.id))
        .filter(CorrectionFlag.report_id == report.id, CorrectionFlag.status == "open")
        .scalar()
        or 0
    )
    return serialize_report(report, open_flags_count=open_flags, include_unapproved_photo=True)


@router.get("/flags", response_model=list[FlagOut])
def list_correction_flags(
    status: Optional[str] = Query(default="open"),
    _: None = Depends(verify_moderator),
    db: Session = Depends(get_db),
):
    query = db.query(CorrectionFlag).join(AccessibilityReport)
    if status:
        query = query.filter(CorrectionFlag.status == status)
    flags = query.order_by(CorrectionFlag.created_at.desc()).all()
    return [
        FlagOut(
            id=f.id,
            report_id=f.report_id,
            report_reference_code=f.report.reference_code,
            report_place_name=f.report.place_name,
            reason=f.reason,
            details=f.details,
            status=f.status,
            created_at=f.created_at,
        )
        for f in flags
    ]


@router.patch("/flags/{flag_id}")
def resolve_correction_flag(
    flag_id: int,
    payload: FlagResolutionIn,
    _: None = Depends(verify_moderator),
    db: Session = Depends(get_db),
):
    flag = db.get(CorrectionFlag, flag_id)
    if not flag:
        raise HTTPException(status_code=404, detail="Correction flag not found.")
    flag.status = payload.status
    db.commit()
    return {"id": flag.id, "status": flag.status}
