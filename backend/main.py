"""Top-level FastAPI entry point allowing `uvicorn main:app` from backend/."""

from app.main import app, create_application

__all__ = ["app", "create_application"]
