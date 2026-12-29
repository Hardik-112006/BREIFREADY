"""Brief version CRUD routes under /api/briefs."""

from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.brief import BriefVersion
from app.models.user import User
from app.schemas.brief import BriefVersionCreate, BriefVersionRead, BriefVersionUpdate
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/briefs", tags=["Briefs (/api/briefs)"])


@router.get("", response_model=List[BriefVersionRead])
def list_briefs(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[BriefVersionRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(BriefVersion)
        .filter(BriefVersion.project_id == project_id)
        .order_by(BriefVersion.version_number.desc())
        .all()
    )
    return [BriefVersionRead.model_validate(item) for item in items]


@router.post("", response_model=BriefVersionRead, status_code=status.HTTP_201_CREATED)
def create_brief(
    payload: BriefVersionCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BriefVersionRead:
    assert_project_owner(db, project_id, current_user)
    max_version = (
        db.query(func.max(BriefVersion.version_number))
        .filter(BriefVersion.project_id == project_id)
        .scalar()
        or 0
    )
    item = BriefVersion(
        project_id=project_id,
        version_number=max_version + 1,
        **payload.model_dump(),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return BriefVersionRead.model_validate(item)


@router.patch("/{brief_id}", response_model=BriefVersionRead)
def update_brief(
    brief_id: int,
    payload: BriefVersionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BriefVersionRead:
    item = db.query(BriefVersion).filter(BriefVersion.id == brief_id).first()
    if item is None:
        raise ResourceNotFoundError("BriefVersion", brief_id)
    assert_project_owner(db, item.project_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return BriefVersionRead.model_validate(item)
