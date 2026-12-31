"""ScopeGuard approved scope and scope change routes under /api/scope."""

from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import BriefReadyException, ResourceNotFoundError
from app.db.session import get_db
from app.models.feasibility import ApprovedScope, ScopeChange
from app.models.user import User
from app.schemas.scope import (
    ApprovedScopeCreate,
    ApprovedScopeRead,
    ScopeChangeCreate,
    ScopeChangeRead,
    ScopeChangeUpdate,
)
from app.services import collaboration as collab
from app.services.collaboration import update_change
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/scope", tags=["ScopeGuard (/api/scope)"])


def _require_unlocked_build(project) -> None:
    if not collab.is_build_unlocked(project):
        raise BriefReadyException(
            "Stage 04 (Build & ScopeGuard) is locked until the client approves the brief.", 409
        )


@router.get("/approved", response_model=List[ApprovedScopeRead])
def list_approved_scopes(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ApprovedScopeRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(ApprovedScope)
        .filter(ApprovedScope.project_id == project_id)
        .order_by(ApprovedScope.id.asc())
        .all()
    )
    return [ApprovedScopeRead.model_validate(item) for item in items]


@router.post("/approved", response_model=ApprovedScopeRead, status_code=status.HTTP_201_CREATED)
def create_approved_scope(
    payload: ApprovedScopeCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApprovedScopeRead:
    project = assert_project_owner(db, project_id, current_user)
    _require_unlocked_build(project)
    item = ApprovedScope(project_id=project_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ApprovedScopeRead.model_validate(item)


@router.get("/changes", response_model=List[ScopeChangeRead])
def list_scope_changes(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ScopeChangeRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(ScopeChange)
        .filter(ScopeChange.project_id == project_id)
        .order_by(ScopeChange.created_at.desc())
        .all()
    )
    return [ScopeChangeRead.model_validate(item) for item in items]


@router.post("/changes", response_model=ScopeChangeRead, status_code=status.HTTP_201_CREATED)
def create_scope_change(
    payload: ScopeChangeCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScopeChangeRead:
    project = assert_project_owner(db, project_id, current_user)
    _require_unlocked_build(project)
    item = ScopeChange(project_id=project_id, **{**payload.model_dump(), "status": "pending"})
    db.add(item)
    db.commit()
    db.refresh(item)
    return ScopeChangeRead.model_validate(item)


@router.patch("/changes/{change_id}", response_model=ScopeChangeRead)
def update_scope_change(
    change_id: int,
    payload: ScopeChangeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScopeChangeRead:
    item = db.query(ScopeChange).filter(ScopeChange.id == change_id).first()
    if item is None:
        raise ResourceNotFoundError("ScopeChange", change_id)
    assert_project_owner(db, item.project_id, current_user)
    update_change(db, item.project, item, payload.model_dump(exclude_unset=True))
    return ScopeChangeRead.model_validate(item)
