"""Client response and approval routes under /api/approvals."""

from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.brief import ApprovalRecord, BriefVersion, ClientResponse
from app.models.user import User
from app.schemas.approval import (
    ApprovalCreate,
    ApprovalRead,
    ClientResponseCreate,
    ClientResponseRead,
)
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/approvals", tags=["Approvals (/api/approvals)"])


@router.get("", response_model=List[ApprovalRead])
def list_approvals(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ApprovalRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(ApprovalRecord)
        .filter(ApprovalRecord.project_id == project_id)
        .order_by(ApprovalRecord.created_at.desc())
        .all()
    )
    return [ApprovalRead.model_validate(item) for item in items]


@router.post("", response_model=ApprovalRead, status_code=status.HTTP_201_CREATED)
def create_approval(
    payload: ApprovalCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApprovalRead:
    project = assert_project_owner(db, project_id, current_user)
    brief = (
        db.query(BriefVersion)
        .filter(
            BriefVersion.id == payload.brief_version_id,
            BriefVersion.project_id == project_id,
        )
        .first()
    )
    if brief is None:
        raise ResourceNotFoundError("BriefVersion", payload.brief_version_id)

    record = ApprovalRecord(project_id=project_id, **payload.model_dump())
    if payload.decision == "approved":
        brief.status = "approved"
        project.status = "approved"
    elif payload.decision == "changes_requested":
        brief.status = "changes_requested"

    db.add(record)
    db.commit()
    db.refresh(record)
    return ApprovalRead.model_validate(record)


@router.get("/client-responses", response_model=List[ClientResponseRead])
def list_client_responses(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ClientResponseRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(ClientResponse)
        .filter(ClientResponse.project_id == project_id)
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
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ClientResponseRead:
    assert_project_owner(db, project_id, current_user)
    item = ClientResponse(project_id=project_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ClientResponseRead.model_validate(item)
