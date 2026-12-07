"""Pydantic schemas for request validation and privacy-safe responses."""
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class RegionOut(BaseModel):
    id: str
    country_code: str
    name_ky: str
    name_ru: str
    name_en: str
    center_lat: float
    center_lng: float
    zoom: int


class CountryOut(BaseModel):
    code: str
    name_ky: str
    name_ru: str
    name_en: str
    center_lat: float
    center_lng: float
    default_zoom: int
    is_active: bool


class ReportPublicOut(BaseModel):
    id: int
    reference_code: str
    country_code: str
    region_id: str
    place_name: str
    address_hint: str
    latitude: float
    longitude: float
    category: str
    barrier_type: str
    description: str
    language: str
    image_url: Optional[str] = None
    moderation_status: str
    verification_status: str
    report_status: str
    moderator_note: str = ""
    open_flags_count: int = 0
    created_at: datetime
    reviewed_at: Optional[datetime] = None


class ReportCreateResponse(BaseModel):
    id: int
    reference_code: str
    moderation_status: str
    verification_status: str
    pii_redacted: bool
    message_ky: str
    message_ru: str
    message_en: str


class FlagCreateIn(BaseModel):
    reason: str = Field(..., min_length=2, max_length=48)
    details: str = Field(default="", max_length=600)


class FlagOut(BaseModel):
    id: int
    report_id: int
    report_reference_code: str
    report_place_name: str
    reason: str
    details: str
    status: str
    created_at: datetime


class ModerationDecisionIn(BaseModel):
    moderation_status: Literal["pending_review", "published", "rejected", "hidden"]
    verification_status: Literal["unverified", "verified"] = "unverified"
    report_status: Literal["open", "in_progress", "resolved"] = "open"
    photo_approved: Optional[bool] = None
    strip_photo: bool = False
    moderator_note: str = Field(default="", max_length=500)


class FlagResolutionIn(BaseModel):
    status: Literal["open", "resolved", "dismissed"]


class SolutionOut(BaseModel):
    id: int
    slug: str
    country_code: str
    category: str
    venue_type: str
    barrier_types: list[str]
    effort_level: str
    title_ky: str
    title_ru: str
    title_en: str
    summary_ky: str
    summary_ru: str
    summary_en: str
    steps_ky: list[str]
    steps_ru: list[str]
    steps_en: list[str]
    local_context_ky: str
    local_context_ru: str
    local_context_en: str
    standards_ref: str


class AssistantRequestIn(BaseModel):
    question: str = Field(..., min_length=3, max_length=1500)
    language: Literal["ky", "ru", "en"] = "ky"
    category: Optional[str] = None
    venue_type: Optional[str] = None
    region_id: Optional[str] = None
    simple_kyrgyz: bool = False


class AssistantResponseOut(BaseModel):
    answer: str
    mode: Literal["gemini_langchain", "local_knowledge_base"]
    model: str
    language: str
    matched_solutions: list[SolutionOut]
    disclaimer: str
