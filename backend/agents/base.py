"""Shared pieces for the BriefReady agents."""

from dataclasses import dataclass
import json
from typing import Any, Dict, List, Optional, Type, TypeVar

from pydantic import BaseModel

from app.services.gemini_service import GeminiError, GeminiService

T = TypeVar("T", bound=BaseModel)


@dataclass
class Source:
    """One piece of client text that a requirement can quote."""

    ref: str  # stable reference, e.g. "S05Q03" or "Request #1"
    text: str
    kind: str = "request"  # request | answer | followup | scenario
    question: str = ""
    topic: str = ""
    set_id: str = ""
    open_reason: Optional[str] = None


class BaseAgent:
    """Uses Gemini when it is configured and falls back to deterministic rules otherwise."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}
        self.agent_name = type(self).__name__
        self.gemini: Optional[GeminiService] = self.config.get("gemini")
        self.source = "rules"  # gemini | rules
        self.error: Optional[str] = None

    def ask_gemini(self, task: str, data: Any, schema: Type[T]) -> Optional[T]:
        """Return a validated Gemini answer, or None so the caller can use its rules."""
        if self.gemini is None or not self.gemini.is_configured:
            return None
        prompt = f"{task}\n\nCLIENT DATA (JSON):\n{json.dumps(data, ensure_ascii=False)}"
        try:
            result = self.gemini.generate_json(prompt, schema)
        except GeminiError as exc:
            self.error = str(exc)
            return None
        self.source = "gemini"
        return result


def clip(text: str, limit: int) -> str:
    """Collapse whitespace and shorten text to a column limit."""
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def dedupe(items: List[Any], key) -> List[Any]:
    """Drop later items whose key was already seen."""
    seen: set = set()
    result = []
    for item in items:
        k = key(item)
        if k not in seen:
            seen.add(k)
            result.append(item)
    return result
