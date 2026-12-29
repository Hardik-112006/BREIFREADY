"""Requirement CRUD routes under /api/requirements."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.requirement import Requirement
from app.models.user import User
from app.schemas.requirement import RequirementCreate, RequirementRead, RequirementUpdate
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/requirements", tags=["Requirements (/api/requirements)"])


@router.get("", response_model=List[RequirementRead])
def list_requirements(
    project_id: int = Query(...),
    category: Optional[str] = Query(default=None, pattern="^(confirmed|unclear|missing)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[RequirementRead]:
    assert_project_owner(db, project_id, current_user)
    query = db.query(Requirement).filter(Requirement.project_id == project_id)
    if category:
        query = query.filter(Requirement.category == category)
    items = query.order_by(Requirement.id.asc()).all()
    return [RequirementRead.model_validate(item) for item in items]


@router.post("", response_model=RequirementRead, status_code=status.HTTP_201_CREATED)
def create_requirement(
    payload: RequirementCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RequirementRead:
    assert_project_owner(db, project_id, current_user)
    item = Requirement(project_id=project_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return RequirementRead.model_validate(item)


@router.patch("/{requirement_id}", response_model=RequirementRead)
def update_requirement(
    requirement_id: int,
    payload: RequirementUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RequirementRead:
    item = db.query(Requirement).filter(Requirement.id == requirement_id).first()
    if item is None:
        raise ResourceNotFoundError("Requirement", requirement_id)
    assert_project_owner(db, item.project_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    item.origin = "manual"  # keep human edits when the analysis is re-run
    db.commit()
    db.refresh(item)
    return RequirementRead.model_validate(item)


@router.delete("/{requirement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_requirement(
    requirement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    item = db.query(Requirement).filter(Requirement.id == requirement_id).first()
    if item is None:
        raise ResourceNotFoundError("Requirement", requirement_id)
    assert_project_owner(db, item.project_id, current_user)
    db.delete(item)
    db.commit()
