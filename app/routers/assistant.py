"""LangChain + Gemini AI Accessibility Assistant endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai_assistant import ask_accessibility_assistant
from app.config import settings
from app.database import get_db
from app.schemas import AssistantRequestIn, AssistantResponseOut

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.get("/status")
def assistant_status():
    return {
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "model": settings.GEMINI_MODEL if settings.GEMINI_API_KEY else "kyrgyzstan-solution-center-db",
        "supported_languages": ["ky", "ru", "en"],
    }


@router.post("/ask", response_model=AssistantResponseOut)
def ask_assistant(payload: AssistantRequestIn, db: Session = Depends(get_db)):
    return ask_accessibility_assistant(db, payload)
