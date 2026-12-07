"""Application settings and canonical domain registries."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Invisible World — Kyrgyzstan Edition")
    DEFAULT_COUNTRY: str = os.getenv("DEFAULT_COUNTRY", "KG")
    DEFAULT_LANGUAGE: str = os.getenv("DEFAULT_LANGUAGE", "ky")
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{(BASE_DIR / 'invisible_world.db').as_posix()}"
    )
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    MODERATOR_PASSWORD: str = os.getenv("MODERATOR_PASSWORD", "kg-review-2026")
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB


settings = Settings()

CATEGORIES = [
    {
        "id": "mobility",
        "ky": "Кыймыл жеткиликтүүлүгү",
        "ru": "Мобильность",
        "en": "Mobility accessibility",
    },
    {
        "id": "visual",
        "ky": "Көрүү жеткиликтүүлүгү",
        "ru": "Зрение",
        "en": "Visual accessibility",
    },
    {
        "id": "hearing",
        "ky": "Угуу жеткиликтүүлүгү",
        "ru": "Слух",
        "en": "Hearing accessibility",
    },
    {
        "id": "sensory",
        "ky": "Сенсордук жеткиликтүүлүк",
        "ru": "Сенсорная доступность",
        "en": "Sensory accessibility",
    },
    {
        "id": "digital",
        "ky": "Санариптик жеткиликтүүлүк",
        "ru": "Цифровая доступность",
        "en": "Digital accessibility",
    },
]

BARRIER_TYPES = [
    {
        "id": "missing_ramp",
        "category": "mobility",
        "ky": "Пандус жок",
        "ru": "Отсутствует пандус",
        "en": "Missing ramp",
    },
    {
        "id": "inaccessible_entrance",
        "category": "mobility",
        "ky": "Кире бериш жеткиликсиз",
        "ru": "Недоступный вход",
        "en": "Inaccessible entrance",
    },
    {
        "id": "broken_elevator",
        "category": "mobility",
        "ky": "Лифт иштебейт",
        "ru": "Сломанный лифт",
        "en": "Broken elevator",
    },
    {
        "id": "inaccessible_sidewalk",
        "category": "mobility",
        "ky": "Тротуар жеткиликсиз",
        "ru": "Недоступный тротуар",
        "en": "Inaccessible sidewalk",
    },
    {
        "id": "missing_braille",
        "category": "visual",
        "ky": "Брайль белгилери жок",
        "ru": "Нет табличек Брайля",
        "en": "Missing Braille signs",
    },
    {
        "id": "missing_subtitles",
        "category": "hearing",
        "ky": "Видеодо субтитр жок",
        "ru": "Нет субтитров в видео",
        "en": "Missing video subtitles",
    },
    {
        "id": "inaccessible_website",
        "category": "digital",
        "ky": "Веб-сайт жеткиликсиз",
        "ru": "Недоступный веб-сайт",
        "en": "Inaccessible website",
    },
    {
        "id": "other",
        "category": "sensory",
        "ky": "Башка тоскоолдук",
        "ru": "Другой барьер",
        "en": "Other accessibility barrier",
    },
]

VENUE_TYPES = [
    {"id": "buildings", "ky": "Имараттар", "ru": "Здания", "en": "Local buildings"},
    {"id": "education", "ky": "Билим берүү", "ru": "Образование", "en": "Educational institutions"},
    {"id": "transport", "ky": "Коомдук транспорт", "ru": "Общественный транспорт", "en": "Public transportation"},
    {"id": "digital", "ky": "Санарип кызматтар", "ru": "Цифровые сервисы", "en": "Digital services"},
]

FLAG_REASONS = [
    {"id": "wrong_location", "ky": "Жайгашкан жери туура эмес", "ru": "Неверная локация", "en": "Wrong location"},
    {"id": "already_fixed", "ky": "Тоскоолдук мурунтан эле оңдолгон", "ru": "Барьер уже устранён", "en": "Barrier already resolved"},
    {"id": "inaccurate_info", "ky": "Маалымат так эмес", "ru": "Неточная информация", "en": "Inaccurate details"},
    {"id": "privacy_concern", "ky": "Жеке маалымат же уруксатсыз сүрөт", "ru": "Личные данные или фото без разрешения", "en": "Personal data or unauthorized photo"},
    {"id": "duplicate", "ky": "Кайталанган билдирүү", "ru": "Дубликат сообщения", "en": "Duplicate report"},
    {"id": "other", "ky": "Башка себеп", "ru": "Другая причина", "en": "Other reason"},
]

VALID_CATEGORY_IDS = {c["id"] for c in CATEGORIES}
VALID_BARRIER_IDS = {b["id"] for b in BARRIER_TYPES}
VALID_VENUE_IDS = {v["id"] for v in VENUE_TYPES}
VALID_FLAG_REASONS = {f["id"] for f in FLAG_REASONS}
