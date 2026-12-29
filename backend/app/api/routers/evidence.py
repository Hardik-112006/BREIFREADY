"""Evidence and quote validation CRUD API routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.project import Project
from app.models.requirement import Evidence, Requirement
from app.schemas.evidence import EvidenceCreate, EvidenceRead, EvidenceUpdate

router = APIRouter(prefix="/projects/{project_id}/evidence", tags=["Evidence"])


@router.get("", response_model=List[EvidenceRead])
def list_evidence(
    requirement_id: Optional[int] = Query(default=None),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[EvidenceRead]:
    """List evidence quotations for a project."""
    query = db.query(Evidence).filter(Evidence.project_id == project.id)
    if requirement_id is not None:
        query = query.filter(Evidence.requirement_id == requirement_id)
    items = query.order_by(Evidence.id.asc()).all()
    return [EvidenceRead.model_validate(item) for item in items]


@router.post("", response_model=EvidenceRead, status_code=status.HTTP_201_CREATED)
def create_evidence(
    payload: EvidenceCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> EvidenceRead:
    """Attach evidence quotation to a project and optional requirement."""
    if payload.requirement_id is not None:
        req = (
            db.query(Requirement)
            .filter(Requirement.id == payload.requirement_id, Requirement.project_id == project.id)
            .first()
        )
        if req is None:
            raise ResourceNotFoundError("Requirement", payload.requirement_id)

    item = Evidence(project_id=project.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return EvidenceRead.model_validate(item)


@router.patch("/{evidence_id}", response_model=EvidenceRead)
def update_evidence(
    evidence_id: int,
    payload: EvidenceUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> EvidenceRead:
    """Update evidence validation notes or contradiction flag."""
    item = (
        db.query(Evidence)
        .filter(Evidence.id == evidence_id, Evidence.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("Evidence", evidence_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    item.origin = "manual"  # keep human edits when the analysis is re-run
    db.commit()
    db.refresh(item)
    return EvidenceRead.model_validate(item)


@router.delete("/{evidence_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_evidence(
    evidence_id: int,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> None:
    """Delete an evidence record."""
    item = (
        db.query(Evidence)
        .filter(Evidence.id == evidence_id, Evidence.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("Evidence", evidence_id)
    db.delete(item)
    db.commit()
