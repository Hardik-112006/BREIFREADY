"""Smart Question Agent: follow-up questions for what the questionnaire left open."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal

from pydantic import BaseModel

from agents.base import BaseAgent, clip, dedupe

MAX_QUESTIONS = 3
_IMPACT = {"high": 0, "medium": 1, "low": 2}


@dataclass
class QuestionsInput:
    """Gaps that need a follow-up question."""

    project_id: int
    unclear_requirements: List[str] = field(default_factory=list)
    missing_requirements: List[str] = field(default_factory=list)
    open_items: List[Dict[str, str]] = field(default_factory=list)  # question, answer, open_reason
    conflicts: List[str] = field(default_factory=list)
    already_asked: List[str] = field(default_factory=list)


@dataclass
class GeneratedQuestionItem:
    """A ranked clarification question."""

    question_text: str
    rationale: str
    rank_order: int = 1
    impact: str = "medium"


@dataclass
class QuestionsOutput:
    """Ranked clarification questions."""

    project_id: int
    questions: List[GeneratedQuestionItem] = field(default_factory=list)
    status: str = "completed"
    source: str = "rules"


class _Question(BaseModel):
    question_text: str
    rationale: str
    impact: Literal["high", "medium", "low"]


class _Questions(BaseModel):
    questions: List[_Question]


_TASK = f"""Write the follow-up questions the freelancer still has to ask this client.
Pick only the gaps that change scope, cost or timing most. Conflicts come first, then open items,
then unclear and missing requirements.
Merge overlapping gaps, skip anything in "already_asked", and return at most {MAX_QUESTIONS} questions.
- question_text: one short, plain-language question that can be answered in a sentence.
- rationale: why it matters for scope, cost or timing.
- impact: how much the answer changes scope, cost or timing."""


class QuestionsAgent(BaseAgent):
    """Generates and ranks clarification questions."""

    def generate_questions(self, payload: QuestionsInput) -> QuestionsOutput:
        """Generate follow-up questions for conflicts, open items and gaps."""
        gaps = {
            "conflicts": payload.conflicts,
            "open_items": payload.open_items,
            "unclear_requirements": payload.unclear_requirements,
            "missing_requirements": payload.missing_requirements,
        }
        result = None
        if any(gaps.values()):
            result = self.ask_gemini(
                _TASK, {**gaps, "already_asked": payload.already_asked}, _Questions
            )
        if result is not None and result.questions:
            items = [
                GeneratedQuestionItem(q.question_text.strip(), q.rationale.strip(), impact=q.impact)
                for q in result.questions
                if len(q.question_text.strip()) >= 3
            ]
        else:
            self.source = "rules"
            items = self._from_rules(payload)
        asked = {a.lower() for a in payload.already_asked}
        items = [i for i in items if i.question_text.lower() not in asked]
        items = dedupe(items, lambda i: i.question_text.lower())
        return QuestionsOutput(
            project_id=payload.project_id,
            questions=self.rank_questions(items)[:MAX_QUESTIONS],
            source=self.source,
        )

    @staticmethod
    def _from_rules(payload: QuestionsInput) -> List[GeneratedQuestionItem]:
        items = [
            GeneratedQuestionItem(f"{c} Which one is right?", "Two answers contradict each other.", impact="high")
            for c in payload.conflicts
        ]
        for o in payload.open_items:
            # Ask for the missing detail itself instead of repeating a question they answered.
            _, found, detail = o["open_reason"].partition("Detail missing: ")
            text, why = (detail, f"Needed to complete: {o['question']}") if found else (o["question"], o["open_reason"])
            if found and o.get("topic"):
                text = f"{o['topic']}: {detail}"
            items.append(GeneratedQuestionItem(text, why, impact="medium"))
        covered = {o.get("topic", "").lower() for o in payload.open_items}
        for title in [*payload.unclear_requirements, *payload.missing_requirements]:
            if title.split(":")[0].lower() in covered:
                continue
            items.append(
                GeneratedQuestionItem(
                    f'Can you be more specific about this: "{clip(title, 160)}"?',
                    "The requirement is not clear enough to estimate.",
                    impact="medium",
                )
            )
        return items

    def rank_questions(self, questions: List[GeneratedQuestionItem]) -> List[GeneratedQuestionItem]:
        """Order by impact and number the questions."""
        ranked = sorted(questions, key=lambda q: _IMPACT.get(q.impact, 1))
        for rank, question in enumerate(ranked, start=1):
            question.rank_order = rank
        return ranked

    def process_client_answers(self, project_id: int, answers: Dict[int, str]) -> Dict[str, Any]:
        """Return the answers that contain something usable for the next analysis."""
        usable = {k: v.strip() for k, v in answers.items() if v and v.strip()}
        return {
            "project_id": project_id,
            "processed_count": len(usable),
            "answers": usable,
            "status": "completed",
        }
