"""SQLAlchemy ORM models designed for Kyrgyzstan first and international expansion later."""
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Country(Base):
    __tablename__ = "countries"

    code: Mapped[str] = mapped_column(String(8), primary_key=True)
    name_ky: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ru: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lng: Mapped[float] = mapped_column(Float, nullable=False)
    default_zoom: Mapped[int] = mapped_column(Integer, default=7)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    regions: Mapped[list["Region"]] = relationship(back_populates="country")


class Region(Base):
    __tablename__ = "regions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    country_code: Mapped[str] = mapped_column(String(8), ForeignKey("countries.code"), index=True)
    name_ky: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ru: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lng: Mapped[float] = mapped_column(Float, nullable=False)
    zoom: Mapped[int] = mapped_column(Integer, default=11)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    country: Mapped["Country"] = relationship(back_populates="regions")
    reports: Mapped[list["AccessibilityReport"]] = relationship(back_populates="region")


class AccessibilityReport(Base):
    __tablename__ = "accessibility_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reference_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    country_code: Mapped[str] = mapped_column(
        String(8), ForeignKey("countries.code"), default="KG", index=True
    )
    region_id: Mapped[str] = mapped_column(String(64), ForeignKey("regions.id"), index=True)

    place_name: Mapped[str] = mapped_column(String(160), nullable=False)
    address_hint: Mapped[str] = mapped_column(String(220), default="")
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    category: Mapped[str] = mapped_column(String(32), index=True)
    barrier_type: Mapped[str] = mapped_column(String(48), index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(8), default="ky")

    # Privacy-first photo handling: stored only with permission, displayed only after review
    image_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    photo_permission: Mapped[bool] = mapped_column(Boolean, default=False)
    photo_approved: Mapped[bool] = mapped_column(Boolean, default=False)

    # Moderation, verification, and barrier resolution statuses
    moderation_status: Mapped[str] = mapped_column(
        String(32), default="pending_review", index=True
    )  # pending_review | published | rejected | hidden
    verification_status: Mapped[str] = mapped_column(
        String(32), default="unverified", index=True
    )  # unverified | verified
    report_status: Mapped[str] = mapped_column(
        String(32), default="open", index=True
    )  # open | in_progress | resolved

    moderator_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    region: Mapped["Region"] = relationship(back_populates="reports")
    flags: Mapped[list["CorrectionFlag"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )


class CorrectionFlag(Base):
    __tablename__ = "correction_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("accessibility_reports.id"), index=True
    )
    reason: Mapped[str] = mapped_column(String(48), nullable=False)
    details: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="open", index=True)  # open | resolved | dismissed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    report: Mapped["AccessibilityReport"] = relationship(back_populates="flags")


class Solution(Base):
    __tablename__ = "solutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    country_code: Mapped[str] = mapped_column(String(8), default="KG", index=True)
    category: Mapped[str] = mapped_column(String(32), index=True)
    venue_type: Mapped[str] = mapped_column(String(32), index=True)  # buildings | education | transport | digital
    barrier_types: Mapped[str] = mapped_column(String(240), default="")
    effort_level: Mapped[str] = mapped_column(String(24), default="medium")  # low | medium | high

    title_ky: Mapped[str] = mapped_column(String(200), nullable=False)
    title_ru: Mapped[str] = mapped_column(String(200), nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)

    summary_ky: Mapped[str] = mapped_column(Text, nullable=False)
    summary_ru: Mapped[str] = mapped_column(Text, nullable=False)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)

    steps_ky: Mapped[str] = mapped_column(Text, nullable=False)  # JSON list
    steps_ru: Mapped[str] = mapped_column(Text, nullable=False)  # JSON list
    steps_en: Mapped[str] = mapped_column(Text, nullable=False)  # JSON list

    local_context_ky: Mapped[str] = mapped_column(Text, default="")
    local_context_ru: Mapped[str] = mapped_column(Text, default="")
    local_context_en: Mapped[str] = mapped_column(Text, default="")

    standards_ref: Mapped[str] = mapped_column(String(180), default="")
