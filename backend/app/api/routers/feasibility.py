"""RealityCheck feasibility assessment API routes."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.feasibility import FeasibilityAssessment
from app.models.project import Project
from app.schemas.feasibility import FeasibilityCreate, FeasibilityRead, FeasibilityUpdate

router = APIRouter(prefix="/projects/{project_id}/feasibility", tags=["Feasibility"])


@router.get("", response_model=List[FeasibilityRead])
def list_feasibility(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[FeasibilityRead]:
    """List feasibility assessments for a project."""
    items = (
        db.query(FeasibilityAssessment)
        .filter(FeasibilityAssessment.project_id == project.id)
        .order_by(FeasibilityAssessment.created_at.desc())
        .all()
    )
    return [FeasibilityRead.model_validate(item) for item in items]


@router.post("", response_model=FeasibilityRead, status_code=status.HTTP_201_CREATED)
def create_feasibility(
    payload: FeasibilityCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> FeasibilityRead:
    """Create a RealityCheck feasibility assessment."""
    item = FeasibilityAssessment(project_id=project.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return FeasibilityRead.model_validate(item)


@router.patch("/{assessment_id}", response_model=FeasibilityRead)
def update_feasibility(
    assessment_id: int,
    payload: FeasibilityUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> FeasibilityRead:
    """Update a feasibility assessment."""
    item = (
        db.query(FeasibilityAssessment)
        .filter(
            FeasibilityAssessment.id == assessment_id,
            FeasibilityAssessment.project_id == project.id,
        )
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("FeasibilityAssessment", assessment_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return FeasibilityRead.model_validate(item)
