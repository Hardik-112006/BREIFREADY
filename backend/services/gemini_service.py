"""Google Gemini API configuration and requirement extraction service interface."""

from typing import Any, Dict, Optional

from app.services.gemini_service import GeminiService as BaseGeminiService
from config import get_settings

settings = get_settings()


class GeminiService(BaseGeminiService):
    """Extended backend-only Gemini service with requirement extraction interface."""

    def extract_requirements_interface(
        self,
        project_id: int,
        raw_text: str,
        source_type: str = "email",
    ) -> Dict[str, Any]:
        """Basic service interface for future Gemini requirement extraction.

        TODO:
            - Initialize `google.genai.Client(api_key=self._api_key)` when configured.
            - Pass structured schema to extract Confirmed, Unclear, and Missing requirements.
        """
        return {
            "project_id": project_id,
            "source_type": source_type,
            "input_length": len(raw_text or ""),
            "model": self.model,
            "configured": self.is_configured,
            "status": "placeholder",
            "extracted": {
                "confirmed": [],
                "unclear": [],
                "missing": [],
            },
        }


def get_gemini_service(api_key: Optional[str] = None) -> GeminiService:
    """Dependency factory for GeminiService."""
    return GeminiService(api_key=api_key)
