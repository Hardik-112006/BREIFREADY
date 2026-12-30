"""Project and ProjectRequest CRUD API routes."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.core.exceptions import PermissionDeniedError, ResourceNotFoundError
from app.db.session import get_db
from app.models.project import Project, ProjectRequest
from app.models.user import User
from app.schemas.project import (
    ProjectCreate,
    ProjectRead,
    ProjectRequestCreate,
    ProjectRequestRead,
    ProjectUpdate,
)
from app.schemas.portal import ProjectCard
from app.services import collaboration

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=List[ProjectCard])
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ProjectCard]:
    """List every project the user takes part in, as client or freelancer."""
    return [ProjectCard.model_validate(p) for p in collaboration.list_projects(db, current_user)]


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRead:
    """Create a new BriefReady project."""
    return ProjectRead.model_validate(collaboration.create_project(db, current_user, payload.model_dump()))


@router.get("/{project_id}", response_model=ProjectCard)
def get_project(
    project: Project = Depends(get_owned_project), current_user: User = Depends(get_current_user)
) -> ProjectCard:
    """One project with its current step."""
    return ProjectCard.model_validate(collaboration.project_card(project, current_user))


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    payload: ProjectUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ProjectRead:
    """Update project metadata or status."""
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return ProjectRead.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a project and all cascaded child records. Only its creator may do this."""
    if project.owner_id != current_user.id:
        raise PermissionDeniedError("Only the person who created this project can delete it.")
    db.delete(project)
    db.commit()


@router.get("/{project_id}/requests", response_model=List[ProjectRequestRead])
def list_project_requests(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[ProjectRequestRead]:
    """List all raw client requests submitted to a project."""
    requests = (
        db.query(ProjectRequest)
        .filter(ProjectRequest.project_id == project.id)
        .order_by(ProjectRequest.created_at.desc())
        .all()
    )
    return [ProjectRequestRead.model_validate(r) for r in requests]


@router.post(
    "/{project_id}/requests",
    response_model=ProjectRequestRead,
    status_code=status.HTTP_201_CREATED,
)
def create_project_request(
    payload: ProjectRequestCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ProjectRequestRead:
    """Submit a raw client message, email, or notes to a project."""
    req = ProjectRequest(project_id=project.id, **payload.model_dump())
    db.add(req)
    db.commit()
    db.refresh(req)
    return ProjectRequestRead.model_validate(req)


@router.delete("/{project_id}/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project_request(
    request_id: int,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> None:
    """Delete a project request."""
    req = (
        db.query(ProjectRequest)
        .filter(ProjectRequest.id == request_id, ProjectRequest.project_id == project.id)
        .first()
    )
    if req is None:
        raise ResourceNotFoundError("ProjectRequest", request_id)
    db.delete(req)
    db.commit()
