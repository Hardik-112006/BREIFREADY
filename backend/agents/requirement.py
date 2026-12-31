"""Requirement Intelligence Agent: extracts requirements and classifies them."""

from dataclasses import dataclass, field
import re
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel

from agents.base import BaseAgent, Source, clip, dedupe
from validators.request_validators import detect_vague_terms

# Sets 1, 11 and 12 describe goals, money and ownership. They go into the brief, not the feature list.
REQUIREMENT_SETS = {f"S{n:02d}" for n in range(2, 11)}
LATER_PHASE = "S04Q06"
PRIORITY_BY_SET = {"S02": "high", "S04": "high", "S05": "critical", "S06": "high", "S08": "high"}
_DECLINED = re.compile(r"^No\b")  # "No uploads", "No, one common workflow"
_ASK = re.compile(r"\b(need|needs|want|wants|should|must|require|requires|would like|have to|can)\b", re.I)


def is_declined(text: str, open_reason: Optional[str]) -> bool:
    """True when the client said something is not needed."""
    return not open_reason and bool(_DECLINED.match(text))


@dataclass
class RequirementInput:
    """Input payload for requirement extraction."""

    project_id: int
    raw_request: str
    source_type: str = "email"
    sources: List[Source] = field(default_factory=list)


@dataclass
class ExtractedRequirementItem:
    """A single extracted requirement candidate."""

    title: str
    description: str
    category: str  # confirmed | unclear | missing
    priority: str = "medium"
    confidence_score: float = 0.0
    quote: str = ""
    source_ref: str = ""
    vague_terms: List[str] = field(default_factory=list)
    notes: str = ""


@dataclass
class RequirementOutput:
    """Categorized requirements."""

    project_id: int
    confirmed: List[ExtractedRequirementItem] = field(default_factory=list)
    unclear: List[ExtractedRequirementItem] = field(default_factory=list)
    missing: List[ExtractedRequirementItem] = field(default_factory=list)
    status: str = "completed"
    source: str = "rules"

    @property
    def items(self) -> List[ExtractedRequirementItem]:
        return [*self.confirmed, *self.unclear, *self.missing]


class _Requirement(BaseModel):
    title: str
    description: str
    category: Literal["confirmed", "unclear", "missing"]
    priority: Literal["low", "medium", "high", "critical"]
    confidence: float
    quote: str
    source_ref: str


class _Requirements(BaseModel):
    requirements: List[_Requirement]


_TASK = """Extract the project's functional and quality requirements from the client data.
Combine related answers into one requirement where that is clearer. Aim for 8 to 30 requirements.
For each requirement:
- title: short and specific. description: one or two sentences on the behaviour that is needed.
- category: "confirmed" only if the client stated it clearly; "unclear" if stated but vague, undecided
  or lacking detail; "missing" if it is needed for this project but the client never covered it.
- quote: an exact, unchanged piece of one source's "text". Leave empty only for "missing".
- source_ref: the "ref" of the quoted source.
- confidence: 0 to 1.
Leave out anything the client declined or wants in a later phase, because confirmed requirements
become the agreed scope. Also leave out goals, budget, deadline and account ownership."""


class RequirementAgent(BaseAgent):
    """Extracts project requirements and classifies them as confirmed, unclear or missing."""

    def extract_requirements(self, payload: RequirementInput) -> RequirementOutput:
        """Extract requirements from discovery answers and client messages."""
        sources = payload.sources or (
            [Source(ref="Request", text=payload.raw_request)] if payload.raw_request.strip() else []
        )
        data = [
            {"ref": s.ref, "question": s.question, "text": s.text, "undecided": s.open_reason}
            for s in sources
        ]
        result = self.ask_gemini(_TASK, data, _Requirements) if sources else None
        if result is not None and result.requirements:
            items = [
                ExtractedRequirementItem(
                    title=clip(r.title, 250),
                    description=r.description.strip(),
                    category=r.category,
                    priority=r.priority,
                    confidence_score=min(1.0, max(0.0, r.confidence)),
                    quote=r.quote.strip(),
                    source_ref=r.source_ref,
                )
                for r in result.requirements
                if len(r.title.strip()) >= 2
            ]
        else:
            self.source = "rules"
            items = self._from_rules(sources)
        items = dedupe(items, lambda i: i.title.lower())
        return RequirementOutput(
            project_id=payload.project_id,
            source=self.source,
            **self.classify_requirements(items),
        )

    @staticmethod
    def _from_rules(sources: List[Source]) -> List[ExtractedRequirementItem]:
        items: List[ExtractedRequirementItem] = []
        for src in sources:
            if src.kind == "answer":
                if src.set_id not in REQUIREMENT_SETS or src.ref == LATER_PHASE:
                    continue
                if is_declined(src.text, src.open_reason):
                    continue
                unknown = src.text == "Not sure"
                category = "missing" if unknown else "unclear" if src.open_reason else "confirmed"
                items.append(
                    ExtractedRequirementItem(
                        title=clip(src.topic if unknown else f"{src.topic}: {src.text}", 250),
                        description=f"{src.question} {src.open_reason or ''}".strip(),
                        category=category,
                        priority=PRIORITY_BY_SET.get(src.set_id, "medium"),
                        confidence_score={"confirmed": 0.9, "unclear": 0.5, "missing": 0.2}[category],
                        quote="" if unknown else src.text,
                        source_ref=src.ref,
                    )
                )
                continue
            if src.kind in ("followup", "scenario"):
                sentences = [src.text]
            else:
                raw_sentences = [
                    s.strip()
                    for s in re.split(r"(?<=[.!?])\s+|\n+", src.text)
                    if len(s.strip()) > 8
                ]
                sentences = [s for s in raw_sentences if _ASK.search(s)] or raw_sentences
                if not sentences and src.text.strip():
                    sentences = [src.text.strip()]
            for sentence in sentences:
                vague = bool(detect_vague_terms(sentence))
                items.append(
                    ExtractedRequirementItem(
                        title=clip(f"{src.topic}: {sentence}" if src.topic else sentence, 120),
                        description=src.question or sentence,
                        category="unclear" if vague else "confirmed",
                        confidence_score=0.5 if vague else 0.7,
                        quote=sentence,
                        source_ref=src.ref,
                    )
                )
        return items

    def classify_requirements(
        self, items: List[ExtractedRequirementItem]
    ) -> Dict[str, List[ExtractedRequirementItem]]:
        """Group requirements into confirmed, unclear and missing."""
        return {
            key: [i for i in items if i.category.lower() == key]
            for key in ("confirmed", "unclear", "missing")
        }

    def structure_requirements(
        self, project_id: int, items: List[ExtractedRequirementItem]
    ) -> Dict[str, Any]:
        """Format requirements as database-ready rows."""
        rows: List[Dict[str, Optional[Any]]] = [
            {
                "project_id": project_id,
                "title": i.title,
                "description": i.description or None,
                "category": i.category,
                "priority": i.priority,
                "confidence_score": i.confidence_score,
            }
            for i in items
        ]
        return {"project_id": project_id, "count": len(rows), "items": rows, "status": "completed"}
