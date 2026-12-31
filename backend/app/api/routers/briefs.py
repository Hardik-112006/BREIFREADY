"""BriefVersion CRUD API routes."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.brief import BriefVersion
from app.models.project import Project
from app.schemas.brief import BriefVersionCreate, BriefVersionRead, BriefVersionUpdate
from app.services import collaboration
from app.services.analysis import update_brief

router = APIRouter(prefix="/projects/{project_id}/briefs", tags=["Briefs"])


@router.get("", response_model=List[BriefVersionRead])
def list_brief_versions(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[BriefVersionRead]:
    """List all brief versions for a project ordered newest first."""
    items = (
        db.query(BriefVersion)
        .filter(BriefVersion.project_id == project.id)
        .order_by(BriefVersion.version_number.desc())
        .all()
    )
    return [BriefVersionRead.model_validate(item) for item in items]


@router.post("", response_model=BriefVersionRead, status_code=status.HTTP_201_CREATED)
def create_brief_version(
    payload: BriefVersionCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> BriefVersionRead:
    """Create a new incremented brief version."""
    max_version = (
        db.query(func.max(BriefVersion.version_number))
        .filter(BriefVersion.project_id == project.id)
        .scalar()
        or 0
    )
    item = BriefVersion(
        project_id=project.id,
        version_number=max_version + 1,
        **payload.model_dump(exclude={"status"}),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return BriefVersionRead.model_validate(item)


@router.patch("/{brief_id}", response_model=BriefVersionRead)
def update_brief_version(
    brief_id: int,
    payload: BriefVersionUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> BriefVersionRead:
    """Update an existing brief version."""
    item = (
        db.query(BriefVersion)
        .filter(BriefVersion.id == brief_id, BriefVersion.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("BriefVersion", brief_id)
    return BriefVersionRead.model_validate(update_brief(db, item, payload.model_dump(exclude_unset=True)))
