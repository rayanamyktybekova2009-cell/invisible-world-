"""PyCharm / CLI entry point for Invisible World — Kyrgyzstan Edition."""
import uvicorn
from app.config import settings


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
