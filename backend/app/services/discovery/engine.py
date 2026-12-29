"""Branching engine for the client discovery questionnaire.

The question bank (``app/data/question_bank.json``) is data only. Every question may carry an
``ask_if`` condition and every set an ``entry_if`` condition. The path is a pure function of the
answers, so changing an early answer immediately re-opens or rules out later questions, and answers
that are no longer on the path are ignored (but not lost).

Conditions: ``{"q": id, "in": [keys]}``, ``{"q": id, "not_in": [keys]}``, ``{"all": [...]}``,
``{"any": [...]}``, ``{"not": {...}}``. They only refer to earlier questions. A question that was
ruled out counts as "not answered": ``in`` is false and ``not_in`` is true.
"""

from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

BANK_PATH = Path(__file__).resolve().parents[2] / "data" / "question_bank.json"
OTHER = "other"
NOT_SURE = "not_sure"
MAX_DETAIL = 2000


class AnswerError(ValueError):
    """Raised when a submitted answer does not fit its question."""


@dataclass(frozen=True)
class Answer:
    """One stored answer: selected option keys plus optional free-text detail."""

    options: tuple
    detail: Optional[str] = None


@dataclass
class Path_:
    """Result of walking the bank with a set of answers."""

    active: List[str] = field(default_factory=list)  # answered and on the path, in order
    pending: List[str] = field(default_factory=list)  # not answered; may still be asked
    skipped: List[str] = field(default_factory=list)  # ruled out by earlier answers
    next_id: Optional[str] = None

    @property
    def is_complete(self) -> bool:
        return not self.pending


@lru_cache()
def load_bank() -> Dict[str, Any]:
    """Load the question bank once."""
    return json.loads(BANK_PATH.read_text(encoding="utf-8"))


@lru_cache()
def question_index() -> Dict[str, Dict[str, Any]]:
    """Map question ID to question, with its set attached."""
    return {
        q["id"]: {**q, "set_id": s["id"], "set_title": s["title"]}
        for s in load_bank()["sets"]
        for q in s["questions"]
    }


def evaluate(cond: Optional[dict], states: Dict[str, Any]) -> Optional[bool]:
    """Evaluate a condition to True, False, or None when it depends on a pending question.

    ``states`` maps question ID to a set of selected keys, or None when the question was ruled out.
    Pending questions are absent from ``states``.
    """
    if cond is None:
        return True
    if "all" in cond:
        results = [evaluate(c, states) for c in cond["all"]]
        return False if False in results else None if None in results else True
    if "any" in cond:
        results = [evaluate(c, states) for c in cond["any"]]
        return True if True in results else None if None in results else False
    if "not" in cond:
        result = evaluate(cond["not"], states)
        return None if result is None else not result
    qid = cond["q"]
    if qid not in states:
        return None
    selected = states[qid] or set()
    if "in" in cond:
        return bool(selected & set(cond["in"]))
    return not (selected & set(cond["not_in"]))


def walk(answers: Dict[str, Answer]) -> Path_:
    """Compute which questions are answered, still possible, and ruled out."""
    path = Path_()
    states: Dict[str, Any] = {}
    for qset in load_bank()["sets"]:
        for question in qset["questions"]:
            conds = [question["ask_if"]]
            if not question["gate"]:  # the screening question itself decides set entry
                conds.append(qset["entry_if"])
            verdict = evaluate({"all": [c for c in conds if c is not None]}, states)
            qid = question["id"]
            if verdict is False:
                states[qid] = None
                path.skipped.append(qid)
            elif verdict and qid in answers:
                states[qid] = set(answers[qid].options)
                path.active.append(qid)
            else:
                path.pending.append(qid)
                if verdict and path.next_id is None:
                    path.next_id = qid
    return path


def validate_answer(question_id: str, options: List[str], detail: Optional[str]) -> Answer:
    """Check an answer against its question and return the normalised value."""
    question = question_index().get(question_id)
    if question is None:
        raise AnswerError(f"Unknown question '{question_id}'.")
    keys = list(dict.fromkeys(options))
    allowed = {o["key"] for o in question["options"]}
    if not question["gate"]:
        allowed.add(OTHER)
    if question["allow_not_sure"]:
        allowed.add(NOT_SURE)
    if not keys:
        raise AnswerError("Choose an option.")
    if set(keys) - allowed:
        raise AnswerError(f"Unknown option for {question_id}: {sorted(set(keys) - allowed)}.")
    if len(keys) > 1:
        if not question["multi"]:
            raise AnswerError("Only one option can be chosen for this question.")
        exclusive = {o["key"] for o in question["options"] if o.get("exclusive")} | {NOT_SURE}
        if set(keys) & exclusive:
            raise AnswerError("That option cannot be combined with others.")

    detail = (detail or "").strip() or None
    if detail and len(detail) > MAX_DETAIL:
        raise AnswerError(f"Please keep the detail under {MAX_DETAIL} characters.")
    if OTHER in keys and not detail:
        raise AnswerError("Please describe your answer when choosing 'Other'.")
    spec = question["detail"]
    if detail and spec and set(keys) & set(spec["options"]):
        if spec["type"] == "amount":
            try:
                amount = float(detail.replace(",", ""))
            except ValueError as exc:
                raise AnswerError("Enter the amount as a number, for example 50000.") from exc
            if not 0 < amount < 1e12:
                raise AnswerError("Enter an amount greater than zero.")
            detail = f"{amount:.2f}".rstrip("0").rstrip(".")
        elif spec["type"] == "date":
            try:
                detail = date.fromisoformat(detail).isoformat()
            except ValueError as exc:
                raise AnswerError("Enter the date as YYYY-MM-DD.") from exc
    return Answer(options=tuple(keys), detail=detail)


def option_labels(question: Dict[str, Any], answer: Answer) -> List[str]:
    """Human-readable labels for the selected options."""
    labels = {o["key"]: o["label"] for o in question["options"]}
    labels.update({OTHER: "Other", NOT_SURE: "Not sure"})
    return [labels[k] for k in answer.options]


def answer_text(question: Dict[str, Any], answer: Answer) -> str:
    """Single-line text of an answer, used as the client's own words for evidence checks."""
    if answer.options == (OTHER,):
        return answer.detail or "Other"
    text = "; ".join(option_labels(question, answer))
    return f"{text} - {answer.detail}" if answer.detail else text


def open_reason(question: Dict[str, Any], answer: Answer) -> Optional[str]:
    """Why an answer still needs a human follow-up, or None when it is settled."""
    if NOT_SURE in answer.options:
        return "The client is not sure."
    if any(o.get("unsure") and o["key"] in answer.options for o in question["options"]):
        return "The client has not decided this yet."
    spec = question["detail"]
    if spec and not answer.detail and set(answer.options) & set(spec["options"]):
        return f"Detail missing: {spec['prompt']}"
    return None


def final_set(answers: Dict[str, Answer]) -> List[Dict[str, Any]]:
    """The narrowed question-and-answer set that is handed to the AI."""
    index = question_index()
    items = []
    for qid in walk(answers).active:
        question, answer = index[qid], answers[qid]
        items.append(
            {
                "question_id": qid,
                "set_id": question["set_id"],
                "set_title": question["set_title"],
                "topic": question["topic"],
                "question": question["text"],
                "options": list(answer.options),
                "answer": answer_text(question, answer),
                "detail": answer.detail,
                "open_reason": open_reason(question, answer),
                "gate": question["gate"],
            }
        )
    return items
