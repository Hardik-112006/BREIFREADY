"""Evidence & Validation Agent: deterministic checks on what the AI suggested."""

from dataclasses import dataclass, field
import re
from typing import Any, Dict, List, Optional, Tuple

from agents.base import BaseAgent, Source
from agents.requirement import ExtractedRequirementItem
from validators.request_validators import detect_vague_terms

_PUNCT = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})
_DURATION = re.compile(r"\b(?:in|within|under)\s+(\d+)\s*(day|week|month)s?\b", re.I)
_BUDGET = re.compile(r"budget[^.\n\d]{0,30}(\d[\d,]*(?:\.\d+)?)\s*(k|lakh|lac)?\b", re.I)


def normalise(text: str) -> str:
    """Lower-case, unify quotes and dashes, and collapse whitespace."""
    return " ".join((text or "").translate(_PUNCT).lower().split())


def find_quote(quote: str, sources: List[Source], prefer: str = "") -> Optional[Source]:
    """Return the source that contains the quote word for word."""
    needle = normalise(quote)
    if not needle:
        return None
    # A single word proves nothing unless it is the client's whole answer.
    partial_ok = len(needle.split()) >= 2
    pattern = re.compile(rf"(?<!\w){re.escape(needle)}(?!\w)")
    for src in sorted(sources, key=lambda s: s.ref != prefer):
        haystack = normalise(src.text)
        if needle == haystack or (partial_ok and pattern.search(haystack)):
            return src
    return None


@dataclass
class ValidationInput:
    """Input payload for validating requirements against client text."""

    project_id: int
    raw_request: str = ""
    items: List[ExtractedRequirementItem] = field(default_factory=list)
    sources: List[Source] = field(default_factory=list)


@dataclass
class ValidationOutput:
    """Checked requirements, contradictions and completeness."""

    project_id: int
    items: List[ExtractedRequirementItem] = field(default_factory=list)
    downgraded: int = 0
    contradictions: List[Dict[str, Any]] = field(default_factory=list)
    completeness_score: float = 0.0
    status: str = "completed"


class ValidationAgent(BaseAgent):
    """Verifies quotations, finds vague words and contradictions, and scores completeness.

    Rule: a requirement cannot be confirmed without a matching client quotation.
    """

    def validate_evidence(self, payload: ValidationInput) -> ValidationOutput:
        """Check every requirement and downgrade the ones that lack evidence."""
        sources = payload.sources or [Source(ref="Request", text=payload.raw_request)]
        downgraded = 0
        for item in payload.items:
            category, notes = self._check(item, sources)
            if category != item.category:
                downgraded += 1
                item.category = category
                item.confidence_score = min(item.confidence_score, 0.5)
            item.notes = notes
        confirmed = sum(i.category == "confirmed" for i in payload.items)
        return ValidationOutput(
            project_id=payload.project_id,
            items=payload.items,
            downgraded=downgraded,
            contradictions=self.detect_contradictions(
                [s.text for s in sources if s.kind != "answer"]
            ),
            completeness_score=self.calculate_requirement_score(confirmed, len(payload.items)),
        )

    def _check(self, item: ExtractedRequirementItem, sources: List[Source]) -> Tuple[str, str]:
        src = find_quote(item.quote, sources, item.source_ref)
        if src is None:
            had_quote, item.quote, item.source_ref = bool(item.quote), "", ""
            if item.category == "missing":
                return "missing", "Not covered by the client yet."
            return "unclear", (
                "The suggested quote was not found in the client's words."
                if had_quote
                else "No client quote supports this."
            )
        item.source_ref = src.ref
        if src.kind == "request":  # option labels are ours, so only free text is checked
            item.vague_terms = detect_vague_terms(item.quote)
        if item.category == "confirmed" and src.open_reason:
            return "unclear", src.open_reason
        if item.category == "confirmed" and item.vague_terms:
            return "unclear", f"Vague wording: {', '.join(item.vague_terms)}."
        return item.category, "Quote verified."

    def detect_vague_words(self, text: str) -> List[str]:
        """Detect ambiguous or unmeasurable terms."""
        return detect_vague_terms(text)

    def detect_contradictions(self, statements: List[str]) -> List[Dict[str, Any]]:
        """Find different deadlines or budgets across client messages."""
        text = "\n".join(statements)
        days = {"day": 1, "week": 7, "month": 30}
        durations = {int(n) * days[u.lower()]: f"{n} {u.lower()}s" for n, u in _DURATION.findall(text)}
        scale = {"k": 1e3, "lakh": 1e5, "lac": 1e5, "": 1}
        budgets = {float(n.replace(",", "")) * scale[u.lower()]: f"{n} {u}".strip() for n, u in _BUDGET.findall(text)}
        found = []
        if len(durations) > 1:
            found.append({"question_ids": [], "message": f"Different deadlines were mentioned: {', '.join(durations.values())}."})
        if len(budgets) > 1:
            found.append({"question_ids": [], "message": f"Different budgets were mentioned: {', '.join(budgets.values())}."})
        return found

    def calculate_requirement_score(self, validated_count: int, total_count: int) -> float:
        """Percentage of requirements that are confirmed with evidence."""
        if total_count <= 0:
            return 0.0
        return round((validated_count / total_count) * 100.0, 2)
