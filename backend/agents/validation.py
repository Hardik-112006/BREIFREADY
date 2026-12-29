"""Evidence & Validation Agent skeleton for quote verification and ambiguity detection."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ValidationInput:
    """Input payload for validating requirements against raw client text."""

    project_id: int
    raw_request: str
    requirement_titles: List[str] = field(default_factory=list)


@dataclass
class EvidenceValidationItem:
    """Structured validation result for a requirement quote."""

    quote_text: str
    vague_terms: List[str] = field(default_factory=list)
    has_contradiction: bool = False
    validation_notes: str = ""


@dataclass
class ValidationOutput:
    """Output structure for evidence, ambiguity, and completeness checks."""

    project_id: int
    validated_items: List[EvidenceValidationItem] = field(default_factory=list)
    completeness_score: float = 0.0
    status: str = "placeholder"


class ValidationAgent:
    """Verifies exact client quotations, detects vague words/contradictions, and scores completeness.

    Important rule: A requirement cannot be marked Confirmed without a matching quotation.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """Initialize the Evidence & Validation Agent."""
        self.config = config or {}
        self.agent_name = "ValidationAgent"

    def validate_evidence(self, payload: ValidationInput) -> ValidationOutput:
        """Verify exact client quotations against raw project request text.

        TODO:
            - Enforce rule: a requirement cannot be marked Confirmed without a matching quotation.
            - Perform deterministic substring/span verification for each claimed quote.
        """
        return ValidationOutput(project_id=payload.project_id, status="placeholder")

    def detect_vague_words(self, text: str) -> List[str]:
        """Detect ambiguous or unmeasurable terms in client statements.

        TODO:
            - Scan text for vague terms (e.g., 'fast', 'modern', 'user-friendly', 'ASAP').
        """
        _ = text
        return []

    def detect_contradictions(self, statements: List[str]) -> List[Dict[str, Any]]:
        """Identify conflicting requirements, timelines, or constraints across client messages.

        TODO:
            - Cross-check dates, budgets, and feature expectations for contradictions.
        """
        _ = statements
        return []

    def calculate_requirement_score(self, validated_count: int, total_count: int) -> float:
        """Calculate requirement completeness score based on evidence-backed items.

        TODO:
            - Weight confirmed requirements with verified quotes higher than unclear/missing items.
        """
        if total_count <= 0:
            return 0.0
        return round((validated_count / total_count) * 100.0, 2)
