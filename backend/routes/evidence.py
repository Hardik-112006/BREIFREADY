"""Evidence CRUD routes under /api/evidence."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.requirement import Evidence, Requirement
from app.models.user import User
from app.schemas.evidence import EvidenceCreate, EvidenceRead, EvidenceUpdate
from validators.request_validators import assert_project_owner, detect_vague_terms

router = APIRouter(prefix="/api/evidence", tags=["Evidence (/api/evidence)"])


@router.get("", response_model=List[EvidenceRead])
def list_evidence(
    project_id: int = Query(...),
    requirement_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[EvidenceRead]:
    assert_project_owner(db, project_id, current_user)
    query = db.query(Evidence).filter(Evidence.project_id == project_id)
    if requirement_id is not None:
        query = query.filter(Evidence.requirement_id == requirement_id)
    return [EvidenceRead.model_validate(e) for e in query.order_by(Evidence.id.asc()).all()]


@router.post("", response_model=EvidenceRead, status_code=status.HTTP_201_CREATED)
def create_evidence(
    payload: EvidenceCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EvidenceRead:
    assert_project_owner(db, project_id, current_user)
    if payload.requirement_id is not None:
        req = (
            db.query(Requirement)
            .filter(Requirement.id == payload.requirement_id, Requirement.project_id == project_id)
            .first()
        )
        if req is None:
            raise ResourceNotFoundError("Requirement", payload.requirement_id)

    data = payload.model_dump()
    if not data.get("vague_terms"):
        detected = detect_vague_terms(payload.quote_text)
        if detected:
            data["vague_terms"] = ", ".join(detected)

    item = Evidence(project_id=project_id, **data)
    db.add(item)
    db.commit()
    db.refresh(item)
    return EvidenceRead.model_validate(item)


@router.patch("/{evidence_id}", response_model=EvidenceRead)
def update_evidence(
    evidence_id: int,
    payload: EvidenceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EvidenceRead:
    item = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if item is None:
        raise ResourceNotFoundError("Evidence", evidence_id)
    assert_project_owner(db, item.project_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    item.origin = "manual"  # keep human edits when the analysis is re-run
    db.commit()
    db.refresh(item)
    return EvidenceRead.model_validate(item)
