"""Re-export of the backend Gemini service."""

from app.services.gemini_service import GeminiError, GeminiService, get_gemini_service

__all__ = ["GeminiError", "GeminiService", "get_gemini_service"]
