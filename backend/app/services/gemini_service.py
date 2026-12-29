"""Google Gemini API configuration and backend-only service wrapper."""

from typing import Any, Dict, Optional

from app.core.config import get_settings

settings = get_settings()


class GeminiService:
    """Backend-only wrapper for Google Gemini API configuration.

    All API keys remain strictly on the backend and are never exposed to clients.
    """

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        self._api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL

    @property
    def is_configured(self) -> bool:
        """Return True if a non-placeholder Gemini API key is configured."""
        return bool(self._api_key and self._api_key != "your-gemini-api-key-here")

    def status_report(self) -> Dict[str, Any]:
        """Return sanitized configuration status without leaking secrets."""
        return {
            "provider": "google-gemini",
            "model": self.model,
            "configured": self.is_configured,
        }

    def generate_placeholder(self, prompt_summary: str) -> Dict[str, Any]:
        """Placeholder method for future Gemini API calls.

        TODO: Initialize `google.genai.Client(api_key=self._api_key)` and invoke
        structured generation when agent intelligence is implemented.
        """
        return {
            "status": "placeholder",
            "model": self.model,
            "configured": self.is_configured,
            "prompt_summary": prompt_summary,
        }


def get_gemini_service() -> GeminiService:
    """Factory function for dependency injection."""
    return GeminiService()
