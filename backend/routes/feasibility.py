"""RealityCheck feasibility routes under /api/feasibility."""

from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.feasibility import FeasibilityAssessment
from app.models.user import User
from app.schemas.feasibility import FeasibilityCreate, FeasibilityRead, FeasibilityUpdate
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/feasibility", tags=["Feasibility (/api/feasibility)"])


@router.get("", response_model=List[FeasibilityRead])
def list_feasibility(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[FeasibilityRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(FeasibilityAssessment)
        .filter(FeasibilityAssessment.project_id == project_id)
        .order_by(FeasibilityAssessment.created_at.desc())
        .all()
    )
    return [FeasibilityRead.model_validate(item) for item in items]


@router.post("", response_model=FeasibilityRead, status_code=status.HTTP_201_CREATED)
def create_feasibility(
    payload: FeasibilityCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FeasibilityRead:
    assert_project_owner(db, project_id, current_user)
    item = FeasibilityAssessment(project_id=project_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return FeasibilityRead.model_validate(item)


@router.patch("/{assessment_id}", response_model=FeasibilityRead)
def update_feasibility(
    assessment_id: int,
    payload: FeasibilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FeasibilityRead:
    item = (
        db.query(FeasibilityAssessment)
        .filter(FeasibilityAssessment.id == assessment_id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("FeasibilityAssessment", assessment_id)
    assert_project_owner(db, item.project_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return FeasibilityRead.model_validate(item)
