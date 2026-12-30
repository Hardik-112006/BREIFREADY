"""Project CRUD routes under /api/projects."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.core.exceptions import PermissionDeniedError
from app.db.session import get_db
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.schemas.portal import ProjectCard
from app.services import collaboration

router = APIRouter(prefix="/api/projects", tags=["Projects (/api/projects)"])


@router.get("", response_model=List[ProjectCard])
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ProjectCard]:
    return [ProjectCard.model_validate(p) for p in collaboration.list_projects(db, current_user)]


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRead:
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
    if project.owner_id != current_user.id:
        raise PermissionDeniedError("Only the person who created this project can delete it.")
    db.delete(project)
    db.commit()
