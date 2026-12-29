"""ClientResponse and ApprovalRecord API routes."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.brief import ApprovalRecord, BriefVersion, ClientResponse
from app.models.project import Project
from app.schemas.approval import (
    ApprovalCreate,
    ApprovalRead,
    ClientResponseCreate,
    ClientResponseRead,
)

router = APIRouter(prefix="/projects/{project_id}", tags=["Approvals"])


@router.get("/client-responses", response_model=List[ClientResponseRead])
def list_client_responses(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[ClientResponseRead]:
    """List client expectation responses for a project."""
    items = (
        db.query(ClientResponse)
        .filter(ClientResponse.project_id == project.id)
        .order_by(ClientResponse.created_at.desc())
        .all()
    )
    return [ClientResponseRead.model_validate(item) for item in items]


@router.post(
    "/client-responses",
    response_model=ClientResponseRead,
    status_code=status.HTTP_201_CREATED,
)
def create_client_response(
    payload: ClientResponseCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ClientResponseRead:
    """Record a client review response."""
    item = ClientResponse(project_id=project.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ClientResponseRead.model_validate(item)


@router.get("/approvals", response_model=List[ApprovalRead])
def list_approvals(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[ApprovalRead]:
    """List approval audit records for a project."""
    items = (
        db.query(ApprovalRecord)
        .filter(ApprovalRecord.project_id == project.id)
        .order_by(ApprovalRecord.created_at.desc())
        .all()
    )
    return [ApprovalRead.model_validate(item) for item in items]


@router.post("/approvals", response_model=ApprovalRead, status_code=status.HTTP_201_CREATED)
def create_approval(
    payload: ApprovalCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ApprovalRead:
    """Record an approval decision for a specific brief version."""
    brief = (
        db.query(BriefVersion)
        .filter(
            BriefVersion.id == payload.brief_version_id,
            BriefVersion.project_id == project.id,
        )
        .first()
    )
    if brief is None:
        raise ResourceNotFoundError("BriefVersion", payload.brief_version_id)

    record = ApprovalRecord(project_id=project.id, **payload.model_dump())
    if payload.decision == "approved":
        brief.status = "approved"
        project.status = "approved"
    elif payload.decision == "changes_requested":
        brief.status = "changes_requested"

    db.add(record)
    db.commit()
    db.refresh(record)
    return ApprovalRead.model_validate(record)
