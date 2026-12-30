"""Stores discovery answers and builds the state the UI needs."""

import secrets
from typing import Any, Dict, List, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BriefReadyException, ResourceNotFoundError
from app.db.base import utc_now
from app.models.discovery import DiscoveryAnswer, DiscoverySession
from app.models.project import Project
from app.services.discovery import engine, facts

COMPLETED = "completed"
IN_PROGRESS = "in_progress"


def get_session(db: Session, project: Project) -> DiscoverySession:
    """Return the project's questionnaire, creating it on first use."""
    query = db.query(DiscoverySession).filter(DiscoverySession.project_id == project.id)
    session = query.first()
    if session is None:
        session = DiscoverySession(project_id=project.id, status=IN_PROGRESS)
        db.add(session)
        try:
            db.commit()
        except IntegrityError:  # another request created it first
            db.rollback()
            session = query.one()
    return session


def get_shared_session(db: Session, token: str) -> DiscoverySession:
    """Find a questionnaire by its private link token."""
    session = db.query(DiscoverySession).filter(DiscoverySession.share_token == token).first()
    if session is None:
        raise BriefReadyException("This link is not valid any more. Ask for a new one.", 404)
    return session


def answers_of(session: Optional[DiscoverySession]) -> Dict[str, engine.Answer]:
    """Stored answers in engine form."""
    known = engine.question_index()
    return {
        a.question_id: engine.Answer(tuple(a.options), a.detail)
        for a in (session.answers if session else [])
        if a.question_id in known
    }


def save_answer(
    db: Session, session: DiscoverySession, question_id: str, options: List[str],
    detail: Optional[str], answered_by: str,
) -> None:
    """Validate and store one answer. Editing a finished questionnaire re-opens it."""
    current = answers_of(session)
    path = engine.walk(current)
    if question_id not in engine.question_index():
        raise ResourceNotFoundError("Question", question_id)
    if question_id not in path.active and question_id != path.next_id:
        raise BriefReadyException("This question does not apply to the answers given so far.", 409)
    try:
        answer = engine.validate_answer(question_id, options, detail)
    except engine.AnswerError as exc:
        raise BriefReadyException(str(exc), 422) from exc
    row = next((a for a in session.answers if a.question_id == question_id), None)
    if row is None:
        row = DiscoveryAnswer(question_id=question_id)
        session.answers.append(row)
    row.options, row.detail, row.answered_by = list(answer.options), answer.detail, answered_by
    session.status, session.completed_at = IN_PROGRESS, None
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise BriefReadyException("This question was just answered elsewhere. Reload the page.", 409) from exc


def complete(db: Session, session: DiscoverySession) -> None:
    """Lock the narrowed question set once nothing is left to ask."""
    path = engine.walk(answers_of(session))
    if not path.is_complete:
        raise BriefReadyException(f"{len(path.pending)} question(s) may still apply. Finish them first.", 409)
    session.status, session.completed_at = COMPLETED, utc_now()
    db.commit()


def share(db: Session, session: DiscoverySession) -> str:
    """Create (or return) the private client link token."""
    if not session.share_token:
        session.share_token = secrets.token_urlsafe(32)
        db.commit()
    return session.share_token


def unshare(db: Session, session: DiscoverySession) -> None:
    """Disable the client link."""
    session.share_token = None
    db.commit()


def _public_question(question: Dict[str, Any], answer: Optional[engine.Answer], for_client: bool) -> Dict[str, Any]:
    options = [{"key": o["key"], "label": o["label"], "exclusive": bool(o.get("exclusive"))} for o in question["options"]]
    if not question["gate"]:
        options.append({"key": engine.OTHER, "label": "Other", "exclusive": False})
    if question["allow_not_sure"]:
        options.append({"key": engine.NOT_SURE, "label": "Not sure", "exclusive": True})
    data = {
        "id": question["id"], "set_id": question["set_id"], "set_title": question["set_title"],
        "topic": question["topic"], "text": question["text"], "multi": question["multi"],
        "options": options, "detail": question["detail"],
        "answer": {"options": list(answer.options), "detail": answer.detail} if answer else None,
    }
    if not for_client:
        data["guidance"] = question["guidance"]
    return data


def _sections(path: engine.Path_, next_id: Optional[str]) -> List[Dict[str, Any]]:
    """Question sets in order, with what is answered, still possible, or not needed."""
    index = engine.question_index()
    sections: Dict[str, Dict[str, Any]] = {}
    for qid, question in index.items():
        row = sections.setdefault(
            question["set_id"],
            {"id": question["set_id"], "title": question["set_title"], "answered": 0, "remaining": 0,
             "current": False, "needed": False},
        )
        row["answered"] += qid in path.active
        row["remaining"] += qid in path.pending
        row["current"] = row["current"] or qid == next_id
        # A screening question alone ("do you need bookings?" - no) does not make a section apply.
        row["needed"] = row["needed"] or qid in path.pending or (qid in path.active and not question["gate"])
    return list(sections.values())


def build_state(session: DiscoverySession, for_client: bool = False) -> Dict[str, Any]:
    """Next question, progress and the answers so far."""
    answers = answers_of(session)
    path = engine.walk(answers)
    index = engine.question_index()
    final = {i["question_id"]: i for i in engine.final_set(answers)}
    answered, pending = len(path.active), len(path.pending)
    state: Dict[str, Any] = {
        "status": session.status,
        "is_complete": path.is_complete,
        "next_question": _public_question(index[path.next_id], None, for_client) if path.next_id else None,
        "answered": [
            {**_public_question(index[qid], answers[qid], for_client), "answer_text": final[qid]["answer"],
             "open_reason": final[qid]["open_reason"]}
            for qid in path.active
        ],
        "sections": _sections(path, path.next_id),
        "progress": {
            "total": len(index), "answered": answered, "possible_remaining": pending,
            "ruled_out": len(path.skipped),
            "percent": round(100 * answered / (answered + pending)) if answered + pending else 100,
        },
    }
    if not for_client:
        state["project_id"] = session.project_id
        state["share_token"] = session.share_token
        state["open_items"] = [i for i in final.values() if i["open_reason"]]
        state["conflicts"] = facts.find_conflicts(answers)
    return state
