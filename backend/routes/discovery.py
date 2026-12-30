"""Conditional discovery questionnaire. Mounted under both /api and /api/v1."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user, get_owned_project
from app.core.exceptions import BriefReadyException
from app.db.session import get_db
from app.models.project import Project
from app.models.user import User
from app.schemas.discovery import AnswerIn
from app.services import collaboration as collab
from app.services.discovery import engine, facts, service

router = APIRouter(tags=["Discovery"])


@router.get("/discovery/question-bank", dependencies=[Depends(get_current_user)])
def get_question_bank() -> Dict[str, Any]:
    """The full question bank with its branch conditions."""
    return engine.load_bank()


@router.get("/projects/{project_id}/discovery")
def get_discovery(project: Project = Depends(get_owned_project), db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Next question, progress, answers, open items and conflicts."""
    return service.build_state(service.get_session(db, project))


@router.put("/projects/{project_id}/discovery/answers/{question_id}")
def put_answer(
    question_id: str, payload: AnswerIn, project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Save or change an answer. Later questions are re-evaluated immediately."""
    session = service.get_session(db, project)
    service.save_answer(db, session, question_id, payload.options, payload.detail, collab.role_in(project, user))
    return service.build_state(session)


@router.post("/projects/{project_id}/discovery/complete")
def complete_discovery(project: Project = Depends(get_owned_project), db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Finalize the narrowed question set so it can be sent to the AI."""
    session = service.get_session(db, project)
    service.complete(db, session)
    return service.build_state(session)


@router.get("/projects/{project_id}/discovery/final-set")
def get_final_set(project: Project = Depends(get_owned_project), db: Session = Depends(get_db)) -> Dict[str, Any]:
    """The exact questions and answers that the AI receives."""
    session = service.get_session(db, project)
    answers = service.answers_of(session)
    return {
        "project_id": project.id, "status": session.status,
        "items": [i for i in engine.final_set(answers) if not i["gate"]],
        "conflicts": facts.find_conflicts(answers),
    }


@router.get("/projects/{project_id}/discovery/technical-notes")
def get_technical_notes(
    project: Project = Depends(get_owned_project), db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Freelancer-only technical starting points. Never shown to the client."""
    collab.require_role(project, user, collab.FREELANCER, "Technical notes are only for the freelancer.")
    answers = service.answers_of(service.get_session(db, project))
    derived = facts.derive_facts(answers)
    return {"facts": derived, "notes": facts.technical_notes(derived) if answers else []}


@router.post("/projects/{project_id}/discovery/share")
def share_discovery(project: Project = Depends(get_owned_project), db: Session = Depends(get_db)) -> Dict[str, str]:
    """Create a private link that lets the client answer without an account."""
    return {"share_token": service.share(db, service.get_session(db, project))}


@router.delete("/projects/{project_id}/discovery/share", status_code=status.HTTP_204_NO_CONTENT)
def unshare_discovery(project: Project = Depends(get_owned_project), db: Session = Depends(get_db)) -> None:
    """Disable the client link."""
    if project.client_id:
        raise BriefReadyException("The client's account uses this page, so it cannot be turned off.", 409)
    service.unshare(db, service.get_session(db, project))


# --- Client link: the token is the only credential, so only the questionnaire is exposed. ---


@router.get("/public/discovery/{token}")
def get_public_discovery(token: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Questionnaire state for the client."""
    session = service.get_shared_session(db, token)
    return {"project_title": session.project.title, **service.build_state(session, for_client=True)}


@router.put("/public/discovery/{token}/answers/{question_id}")
def put_public_answer(
    token: str, question_id: str, payload: AnswerIn, db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
) -> Dict[str, Any]:
    """Save an answer from the client."""
    session = service.get_shared_session(db, token)
    collab.require_client_writer(session, user)
    if session.status == service.COMPLETED:
        raise BriefReadyException("These answers were already submitted.", 409)
    service.save_answer(db, session, question_id, payload.options, payload.detail, "client")
    return {"project_title": session.project.title, **service.build_state(session, for_client=True)}


@router.post("/public/discovery/{token}/complete")
def complete_public_discovery(
    token: str, db: Session = Depends(get_db), user: Optional[User] = Depends(get_optional_user)
) -> Dict[str, Any]:
    """The client submits the finished questionnaire."""
    session = service.get_shared_session(db, token)
    collab.require_client_writer(session, user)
    service.complete(db, session)
    return {"project_title": session.project.title, **service.build_state(session, for_client=True)}
