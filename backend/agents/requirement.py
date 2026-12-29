"""Requirement Intelligence Agent skeleton for extracting and classifying requirements."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class RequirementInput:
    """Input payload for requirement extraction."""

    project_id: int
    raw_request: str
    source_type: str = "email"


@dataclass
class ExtractedRequirementItem:
    """Represents a single extracted requirement candidate."""

    title: str
    description: str
    category: str  # confirmed | unclear | missing
    priority: str = "medium"
    confidence_score: float = 0.0


@dataclass
class RequirementOutput:
    """Output structure containing categorized requirements."""

    project_id: int
    confirmed: List[ExtractedRequirementItem] = field(default_factory=list)
    unclear: List[ExtractedRequirementItem] = field(default_factory=list)
    missing: List[ExtractedRequirementItem] = field(default_factory=list)
    status: str = "placeholder"


class RequirementAgent:
    """Extracts requirements from unstructured client requests and classifies them."""

    def __init__(self, gemini_service: Optional[Any] = None) -> None:
        """Initialize the Requirement Intelligence Agent."""
        self.gemini_service = gemini_service
        self.agent_name = "RequirementAgent"

    def extract_requirements(self, payload: RequirementInput) -> RequirementOutput:
        """Extract and classify requirements into Confirmed, Unclear, and Missing.

        TODO:
            - Implement Gemini-backed requirement extraction with structured JSON schema.
            - Classify each requirement with confidence scoring.
            - Detect missing standard functional/non-functional requirements.
        """
        return RequirementOutput(project_id=payload.project_id, status="placeholder")
