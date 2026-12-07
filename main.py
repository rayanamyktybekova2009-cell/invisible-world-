"""Main PyCharm entry point for Invisible World — Kyrgyzstan Edition."""
import uvicorn
from app.config import settings
from app.main import app

__all__ = ["app"]


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
