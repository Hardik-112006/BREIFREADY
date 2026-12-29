"""Project and ProjectRequest CRUD API routes."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.core.exceptions import ResourceNotFoundError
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

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=List[ProjectRead])
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ProjectRead]:
    """List all projects owned by the authenticated user."""
    projects = (
        db.query(Project)
        .filter(Project.owner_id == current_user.id)
        .order_by(Project.updated_at.desc())
        .all()
    )
    return [ProjectRead.model_validate(p) for p in projects]


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRead:
    """Create a new BriefReady project."""
    project = Project(owner_id=current_user.id, **payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return ProjectRead.model_validate(project)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project: Project = Depends(get_owned_project)) -> ProjectRead:
    """Retrieve a single project by ID."""
    return ProjectRead.model_validate(project)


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
) -> None:
    """Delete a project and all cascaded child records."""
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
