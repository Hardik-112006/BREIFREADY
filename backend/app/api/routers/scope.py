"""ScopeGuard approved scope and scope-change API routes."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project
from app.core.exceptions import BriefReadyException, ResourceNotFoundError
from app.db.session import get_db
from app.models.feasibility import ApprovedScope, ScopeChange
from app.models.project import Project
from app.schemas.scope import (
    ApprovedScopeCreate,
    ApprovedScopeRead,
    ScopeChangeCreate,
    ScopeChangeRead,
    ScopeChangeUpdate,
)
from app.services import collaboration as collab
from app.services.collaboration import update_change

router = APIRouter(prefix="/projects/{project_id}/scope", tags=["ScopeGuard"])


def _require_unlocked_build(project: Project) -> None:
    if not collab.is_build_unlocked(project):
        raise BriefReadyException(
            "Stage 04 (Build & ScopeGuard) is locked until the client approves the brief.", 409
        )


@router.get("/approved", response_model=List[ApprovedScopeRead])
def list_approved_scopes(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[ApprovedScopeRead]:
    """List baseline approved scope items."""
    items = (
        db.query(ApprovedScope)
        .filter(ApprovedScope.project_id == project.id)
        .order_by(ApprovedScope.id.asc())
        .all()
    )
    return [ApprovedScopeRead.model_validate(item) for item in items]


@router.post("/approved", response_model=ApprovedScopeRead, status_code=status.HTTP_201_CREATED)
def create_approved_scope(
    payload: ApprovedScopeCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ApprovedScopeRead:
    """Create a baseline approved scope item."""
    _require_unlocked_build(project)
    item = ApprovedScope(project_id=project.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ApprovedScopeRead.model_validate(item)


@router.get("/changes", response_model=List[ScopeChangeRead])
def list_scope_changes(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[ScopeChangeRead]:
    """List scope change requests."""
    items = (
        db.query(ScopeChange)
        .filter(ScopeChange.project_id == project.id)
        .order_by(ScopeChange.created_at.desc())
        .all()
    )
    return [ScopeChangeRead.model_validate(item) for item in items]


@router.post("/changes", response_model=ScopeChangeRead, status_code=status.HTTP_201_CREATED)
def create_scope_change(
    payload: ScopeChangeCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ScopeChangeRead:
    """Log a new scope change request."""
    _require_unlocked_build(project)
    item = ScopeChange(project_id=project.id, **{**payload.model_dump(), "status": "pending"})
    db.add(item)
    db.commit()
    db.refresh(item)
    return ScopeChangeRead.model_validate(item)


@router.patch("/changes/{change_id}", response_model=ScopeChangeRead)
def update_scope_change(
    change_id: int,
    payload: ScopeChangeUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ScopeChangeRead:
    """Update a scope change decision or impact estimates."""
    _require_unlocked_build(project)
    item = (
        db.query(ScopeChange)
        .filter(ScopeChange.id == change_id, ScopeChange.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("ScopeChange", change_id)
    update_change(db, project, item, payload.model_dump(exclude_unset=True))
    return ScopeChangeRead.model_validate(item)
