# Invisible World — Kyrgyzstan Edition (`Көрүнбөгөн Дүйнө — Кыргызстан`)

A civic accessibility platform focused on the **Kyrgyz Republic** (`KG`), built with an architecture ready for international expansion.

## Core Capabilities
- **Localization:** Kyrgyz (`ky`, default) with natural translations, plus Russian (`ru`) and English (`en`).
- **Geographical Coverage:** All 9 regions of Kyrgyzstan (Bishkek, Osh City, Chuy, Talas, Naryn, Issyk-Kul, Osh Region, Jalal-Abad, Batken) backed by a multi-country (`countries` / `regions`) SQLAlchemy schema.
- **Accessibility Categories:** Mobility, Visual, Hearing, Sensory, and Digital accessibility.
- **Kyrgyzstan Accessibility Map:** Interactive Leaflet + OpenStreetMap map with region, category, verification, and status filters, plus click-to-pick coordinates.
- **Privacy-First Problem Reporting:** Pre-publication moderation queue, automatic PII redaction (phones, emails, IDs), explicit photo publication consent, automatic EXIF/GPS stripping, and protected media serving.
- **Verification & Corrections:** Clear visual and filterable separation between **Verified** and **Unverified** reports, plus a "Report incorrect information" workflow on every published report.
- **LangChain + Gemini AI Assistant:** Understands Kyrgyz, Russian, and English, grounds advice in the local Kyrgyzstan Solution Center SQLite database, supports simple Kyrgyz explanations, and strictly avoids medical diagnoses.
- **Kyrgyzstan Solution Center:** Practical recommendations tailored to local buildings, educational institutions, public transportation, and digital services.
- **Live Local Dashboard:** 100% real statistics queried directly from SQLite — zero fabricated numbers.
- **Futuristic Accessible Design:** Midnight blue background, electric blue accents, purple gradients, interactive 3D Three.js globe focused on Kyrgyzstan, plus high-contrast and reduce-motion controls.

## Project Structure (PyCharm-Ready)
```
invisible-world/
├── run.py                  # PyCharm run entry point (starts uvicorn)
├── requirements.txt
├── .env.example
├── app/
│   ├── main.py             # FastAPI app, media privacy gate, Jinja2 index
│   ├── config.py           # Settings & localized domain registries
│   ├── database.py         # SQLAlchemy engine & sessions
│   ├── models.py           # Country, Region, AccessibilityReport, CorrectionFlag, Solution
│   ├── schemas.py          # Pydantic schemas
│   ├── seed_data.py        # 9 Kyrgyzstan regions + Kyrgyzstan Solution Center entries
│   ├── privacy.py          # PII sanitization + EXIF-stripping image upload handler
│   ├── ai_assistant.py     # LangChain + Gemini advisor grounded on local SQLite DB
│   └── routers/            # regions, reports, solutions, dashboard, assistant, moderation
├── templates/index.html
├── static/css/styles.css
├── static/js/              # i18n.js, globe.js, map.js, app.js
└── tests/test_api.py
```

## Quick Start in PyCharm or Terminal
1. Open `invisible-world/` in PyCharm and select `.venv\Scripts\python.exe` as the Python interpreter.
2. Copy `.env.example` to `.env` and optionally add your `GEMINI_API_KEY` (without a key, the assistant runs transparently in Local Solution Center Mode).
3. Run `run.py` in PyCharm, or from terminal:
   ```powershell
   .\.venv\Scripts\python.exe run.py
   ```
4. Open `http://127.0.0.1:8000` in your browser.
5. Default dev moderator password (change in `.env`): `kg-review-2026`.

## Running Tests
```powershell
.\.venv\Scripts\pytest.exe -v
```
