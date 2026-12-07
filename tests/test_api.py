"""Automated API and privacy verification tests for Invisible World — Kyrgyzstan Edition."""
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.seed_data import seed_initial_data


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    test_db_path = tmp_path / "test_invisible_world.db"
    test_uploads = tmp_path / "uploads"
    test_uploads.mkdir()

    monkeypatch.setattr(settings, "UPLOAD_DIR", test_uploads)
    monkeypatch.setattr(settings, "MODERATOR_PASSWORD", "test-mod-secret")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    engine = create_engine(
        f"sqlite:///{test_db_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    seed_initial_data(db)
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def _make_sample_png() -> bytes:
    img = Image.new("RGB", (80, 60), color=(37, 99, 235))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_meta_regions_and_zero_fake_reports(client: TestClient):
    meta = client.get("/api/meta").json()
    assert meta["default_country"] == "KG"
    assert meta["default_language"] == "ky"
    assert len(meta["regions"]) == 9
    assert {r["id"] for r in meta["regions"]} == {
        "bishkek",
        "osh_city",
        "chuy",
        "talas",
        "naryn",
        "issyk_kul",
        "osh_region",
        "jalal_abad",
        "batken",
    }
    assert len(meta["categories"]) == 5
    assert len(meta["barrier_types"]) == 8

    # Must NEVER show fake user reports
    reports = client.get("/api/reports").json()
    assert reports == []

    dash = client.get("/api/dashboard").json()
    assert dash["summary"]["total_published"] == 0
    assert dash["summary"]["pending_review"] == 0
    assert dash["summary"]["solutions_count"] >= 10
    assert len(dash["by_region"]) == 9


def test_privacy_moderation_photo_permission_and_flagging_lifecycle(client: TestClient):
    png_bytes = _make_sample_png()

    # 1. Uploading a photo WITHOUT explicit permission must be rejected
    bad_photo = client.post(
        "/api/reports",
        data={
            "region_id": "bishkek",
            "place_name": "Поликлиника №1",
            "latitude": "42.8746",
            "longitude": "74.5698",
            "category": "mobility",
            "barrier_type": "missing_ramp",
            "description": "Кире бериште пандус жок, тепкич бийик.",
            "language": "ky",
            "no_personal_info_confirmed": "true",
            "photo_permission": "false",
        },
        files={"image": ("ramp.png", png_bytes, "image/png")},
    )
    assert bad_photo.status_code == 400

    # 2. Valid submission with accidental PII (phone/email) gets sanitized & enters pending_review
    created = client.post(
        "/api/reports",
        data={
            "region_id": "bishkek",
            "place_name": "Борбордук китепкана",
            "address_hint": "Чүй пр. 120",
            "latitude": "42.8755",
            "longitude": "74.5812",
            "category": "mobility",
            "barrier_type": "missing_ramp",
            "description": "Кире бериште пандус жок. Байланыш: +996 555 123 456 же user@example.kg",
            "language": "ky",
            "no_personal_info_confirmed": "true",
            "photo_permission": "true",
        },
        files={"image": ("entrance.png", png_bytes, "image/png")},
    )
    assert created.status_code == 201
    payload = created.json()
    assert payload["moderation_status"] == "pending_review"
    assert payload["verification_status"] == "unverified"
    assert payload["pii_redacted"] is True
    report_id = payload["id"]

    # 3. Not visible on public map yet!
    assert client.get("/api/reports").json() == []
    dash_pending = client.get("/api/dashboard").json()
    assert dash_pending["summary"]["pending_review"] == 1
    assert dash_pending["summary"]["total_published"] == 0

    # 4. Unauthorized moderation rejected
    assert client.get("/api/moderation/reports", headers={"X-Moderator-Password": "wrong"}).status_code == 401

    # 5. Moderator inspects pending report & protected media
    mod_headers = {"X-Moderator-Password": "test-mod-secret"}
    mod_list = client.get("/api/moderation/reports", headers=mod_headers).json()
    assert len(mod_list) == 1
    assert "[phone redacted]" in mod_list[0]["description"]
    assert "[email redacted]" in mod_list[0]["description"]
    media_url = mod_list[0]["image_url"]
    assert media_url is not None

    # Public access to unapproved media is blocked (403), moderator access succeeds (200)
    assert client.get(media_url).status_code == 403
    assert client.get(media_url, headers=mod_headers).status_code == 200

    # 6. Moderator publishes report as Verified and approves photo
    approved = client.patch(
        f"/api/moderation/reports/{report_id}",
        headers=mod_headers,
        json={
            "moderation_status": "published",
            "verification_status": "verified",
            "report_status": "open",
            "photo_approved": True,
            "strip_photo": False,
        },
    )
    assert approved.status_code == 200

    # Now public list, media, and dashboard reflect the live verified report
    pub_reports = client.get("/api/reports?region_id=bishkek&verification_status=verified").json()
    assert len(pub_reports) == 1
    assert pub_reports[0]["verification_status"] == "verified"
    assert client.get(media_url).status_code == 200

    dash_live = client.get("/api/dashboard").json()
    assert dash_live["summary"]["total_published"] == 1
    assert dash_live["summary"]["verified"] == 1
    assert dash_live["summary"]["pending_review"] == 0

    # 7. Public user flags incorrect information
    flag_res = client.post(
        f"/api/reports/{report_id}/flags",
        json={"reason": "already_fixed", "details": "Пандус жаңы орнотулду."},
    )
    assert flag_res.status_code == 201
    flag_id = flag_res.json()["id"]

    flags = client.get("/api/moderation/flags", headers=mod_headers).json()
    assert len(flags) == 1
    assert flags[0]["id"] == flag_id

    resolve_res = client.patch(
        f"/api/moderation/flags/{flag_id}",
        headers=mod_headers,
        json={"status": "resolved"},
    )
    assert resolve_res.status_code == 200


def test_solutions_and_ai_assistant_safety(client: TestClient):
    sols = client.get("/api/solutions?category=visual").json()
    assert len(sols) >= 2

    # Multilingual accessibility inquiry grounded in local Solution Center
    ai_res = client.post(
        "/api/assistant/ask",
        json={
            "question": "Мектептин кире беришинде пандус жок, кантип оңдосо болот?",
            "language": "ky",
            "simple_kyrgyz": True,
        },
    )
    assert ai_res.status_code == 200
    ai_data = ai_res.json()
    assert ai_data["language"] == "ky"
    assert len(ai_data["matched_solutions"]) >= 1
    assert "диагноз" in ai_data["disclaimer"].lower()

    # Medical query guardrail
    med_res = client.post(
        "/api/assistant/ask",
        json={
            "question": "Can you diagnose my hearing loss and prescribe medication?",
            "language": "en",
            "simple_kyrgyz": False,
        },
    )
    assert med_res.status_code == 200
    assert "medical diagnoses" in med_res.json()["answer"].lower()


def test_homepage_renders_kyrgyz_default(client: TestClient):
    res = client.get("/")
    assert res.status_code == 200
    assert 'lang="ky"' in res.text
    assert "КӨРҮНБӨГӨН ДҮЙНӨ" in res.text
