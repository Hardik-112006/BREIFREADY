"""Client request routes under /api/requests."""

from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.project import ProjectRequest
from app.models.user import User
from app.schemas.project import ProjectRequestCreate, ProjectRequestRead
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/requests", tags=["Requests (/api/requests)"])


@router.get("", response_model=List[ProjectRequestRead])
def list_requests(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ProjectRequestRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(ProjectRequest)
        .filter(ProjectRequest.project_id == project_id)
        .order_by(ProjectRequest.created_at.desc())
        .all()
    )
    return [ProjectRequestRead.model_validate(r) for r in items]


@router.post("", response_model=ProjectRequestRead, status_code=status.HTTP_201_CREATED)
def create_request(
    payload: ProjectRequestCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRequestRead:
    assert_project_owner(db, project_id, current_user)
    item = ProjectRequest(project_id=project_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ProjectRequestRead.model_validate(item)


@router.delete("/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    item = db.query(ProjectRequest).filter(ProjectRequest.id == request_id).first()
    if item is None:
        raise ResourceNotFoundError("ProjectRequest", request_id)
    assert_project_owner(db, item.project_id, current_user)
    db.delete(item)
    db.commit()
