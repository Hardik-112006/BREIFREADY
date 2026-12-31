"""Matching clients with freelancers. Mounted under /api and /api/v1."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.db.session import get_db
from app.models.project import Project
from app.models.user import User
from app.schemas.matching import DeclineIn, MatchRequestIn
from app.services import matching

router = APIRouter(tags=["Matching"])


@router.get("/match/skills")
def list_skills() -> List[Dict[str, str]]:
    """Skills a freelancer can put on their profile."""
    return [{"key": key, "label": matching.label(key)} for key in matching.SKILLS]


@router.get("/projects/{project_id}/matches")
def get_matches(
    project: Project = Depends(get_owned_project), db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """The client's three best matches, with the reasons, and earlier requests."""
    return matching.client_view(db, project, user)


@router.post("/projects/{project_id}/match-requests", status_code=status.HTTP_201_CREATED)
def send_request(
    payload: MatchRequestIn, project: Project = Depends(get_owned_project), db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Ask one freelancer to take the project."""
    matching.send_request(db, project, user, payload.freelancer_id, payload.message)
    return matching.client_view(db, project, user)


@router.delete("/projects/{project_id}/match-requests/{request_id}")
def cancel_request(
    request_id: int, project: Project = Depends(get_owned_project), db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Take a request back before the freelancer answers."""
    matching.cancel_request(db, project, user, request_id)
    db.refresh(project)
    return matching.client_view(db, project, user)


@router.get("/match-requests")
def get_inbox(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> List[Dict[str, Any]]:
    """Open requests for the signed-in freelancer."""
    return matching.inbox(db, user)


@router.post("/match-requests/{request_id}/accept")
def accept_request(
    request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Dict[str, int]:
    """Join the project as its freelancer."""
    return {"project_id": matching.accept(db, user, request_id).id}


@router.post("/match-requests/{request_id}/decline", status_code=status.HTTP_204_NO_CONTENT)
def decline_request(
    request_id: int, payload: DeclineIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> None:
    """Say no. The client can then ask the next match."""
    matching.decline(db, user, request_id, payload.reason)
