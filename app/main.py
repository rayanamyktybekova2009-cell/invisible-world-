"""Main FastAPI application for Invisible World — Kyrgyzstan Edition."""
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import BASE_DIR, settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import AccessibilityReport
from app.routers import assistant, dashboard, moderation, regions, reports, solutions
from app.seed_data import seed_initial_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Kyrgyzstan-focused accessibility platform with international-ready architecture, "
        "privacy-first moderation, Leaflet map, Solution Center, and LangChain + Gemini AI."
    ),
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app.include_router(regions.router)
app.include_router(reports.router)
app.include_router(solutions.router)
app.include_router(dashboard.router)
app.include_router(assistant.router)
app.include_router(moderation.router)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "country": settings.DEFAULT_COUNTRY,
        "default_language": settings.DEFAULT_LANGUAGE,
    }


@app.get("/api/media/{filename}")
def serve_approved_media(
    filename: str,
    x_moderator_password: str = Header(default=""),
    db: Session = Depends(get_db),
):
    """Serve uploaded barrier photos ONLY when consented & approved, or to an authenticated moderator."""
    safe_name = Path(filename).name
    if safe_name != filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    report = (
        db.query(AccessibilityReport)
        .filter(AccessibilityReport.image_filename == safe_name)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Image not found.")

    is_moderator = bool(
        x_moderator_password
        and secrets.compare_digest(x_moderator_password, settings.MODERATOR_PASSWORD)
    )
    is_publicly_approved = (
        report.moderation_status == "published"
        and report.photo_permission
        and report.photo_approved
    )

    if not (is_publicly_approved or is_moderator):
        raise HTTPException(status_code=403, detail="Photo is awaiting moderation or not approved.")

    file_path = settings.UPLOAD_DIR / safe_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Image file missing.")
    return FileResponse(file_path)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"app_name": settings.APP_NAME},
    )
