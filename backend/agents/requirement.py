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
    category: str  # Confirmed | Unclear | Missing
    priority: str = "medium"
    confidence_score: float = 0.0


@dataclass
class RequirementOutput:
    """Output structure containing categorized requirements."""

    project_id: int
    confirmed: List[ExtractedRequirementItem] = field(default_factory=list)
    unclear: List[ExtractedRequirementItem] = field(default_factory=list)
    missing: List[ExtractedRequirementItem] = field(default_factory=list)
    project_details: Dict[str, Any] = field(default_factory=dict)
    status: str = "placeholder"


class RequirementAgent:
    """Extracts project requirements and classifies them into Confirmed, Unclear, and Missing."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """Initialize the Requirement Intelligence Agent."""
        self.config = config or {}
        self.agent_name = "RequirementAgent"

    def extract_requirements(self, payload: RequirementInput) -> RequirementOutput:
        """Extract candidate requirements and key project details from unstructured text.

        TODO:
            - Invoke backend Gemini service interface to parse raw client text.
            - Extract functional, non-functional, and constraint candidates.
        """
        return RequirementOutput(project_id=payload.project_id, status="placeholder")

    def classify_requirements(
        self, items: List[ExtractedRequirementItem]
    ) -> Dict[str, List[ExtractedRequirementItem]]:
        """Classify extracted requirements into Confirmed, Unclear, and Missing buckets.

        TODO:
            - Apply classification rules and defer Confirmed status until ValidationAgent verifies evidence.
        """
        return {
            "confirmed": [item for item in items if item.category.lower() == "confirmed"],
            "unclear": [item for item in items if item.category.lower() == "unclear"],
            "missing": [item for item in items if item.category.lower() == "missing"],
        }

    def structure_requirements(self, project_id: int, items: List[ExtractedRequirementItem]) -> Dict[str, Any]:
        """Format classified requirements into normalized database-ready structures.

        TODO:
            - Normalize titles, descriptions, priorities, and initial status fields.
        """
        return {
            "project_id": project_id,
            "count": len(items),
            "items": [],
            "status": "placeholder",
        }
