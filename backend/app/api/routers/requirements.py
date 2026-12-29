"""Requirement CRUD and categorization API routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.project import Project
from app.models.requirement import Requirement
from app.schemas.requirement import RequirementCreate, RequirementRead, RequirementUpdate

router = APIRouter(prefix="/projects/{project_id}/requirements", tags=["Requirements"])


@router.get("", response_model=List[RequirementRead])
def list_requirements(
    category: Optional[str] = Query(default=None, pattern="^(confirmed|unclear|missing)$"),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[RequirementRead]:
    """List requirements for a project, optionally filtered by category."""
    query = db.query(Requirement).filter(Requirement.project_id == project.id)
    if category:
        query = query.filter(Requirement.category == category)
    items = query.order_by(Requirement.id.asc()).all()
    return [RequirementRead.model_validate(item) for item in items]


@router.post("", response_model=RequirementRead, status_code=status.HTTP_201_CREATED)
def create_requirement(
    payload: RequirementCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> RequirementRead:
    """Create a new requirement for a project."""
    item = Requirement(project_id=project.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return RequirementRead.model_validate(item)


@router.patch("/{requirement_id}", response_model=RequirementRead)
def update_requirement(
    requirement_id: int,
    payload: RequirementUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> RequirementRead:
    """Update a requirement's category, priority, or details."""
    item = (
        db.query(Requirement)
        .filter(Requirement.id == requirement_id, Requirement.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("Requirement", requirement_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    item.origin = "manual"  # keep human edits when the analysis is re-run
    db.commit()
    db.refresh(item)
    return RequirementRead.model_validate(item)


@router.delete("/{requirement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_requirement(
    requirement_id: int,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> None:
    """Delete a requirement."""
    item = (
        db.query(Requirement)
        .filter(Requirement.id == requirement_id, Requirement.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("Requirement", requirement_id)
    db.delete(item)
    db.commit()
