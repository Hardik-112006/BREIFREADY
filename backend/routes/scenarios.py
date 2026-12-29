"""ScenarioStress routes under /api/scenarios."""

from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.requirement import Scenario
from app.models.user import User
from app.schemas.scenario import ScenarioCreate, ScenarioRead, ScenarioUpdate
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/scenarios", tags=["Scenarios (/api/scenarios)"])


@router.get("", response_model=List[ScenarioRead])
def list_scenarios(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ScenarioRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(Scenario)
        .filter(Scenario.project_id == project_id)
        .order_by(Scenario.id.asc())
        .all()
    )
    return [ScenarioRead.model_validate(s) for s in items]


@router.post("", response_model=ScenarioRead, status_code=status.HTTP_201_CREATED)
def create_scenario(
    payload: ScenarioCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScenarioRead:
    assert_project_owner(db, project_id, current_user)
    item = Scenario(project_id=project_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ScenarioRead.model_validate(item)


@router.patch("/{scenario_id}", response_model=ScenarioRead)
def update_scenario(
    scenario_id: int,
    payload: ScenarioUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScenarioRead:
    item = db.query(Scenario).filter(Scenario.id == scenario_id).first()
    if item is None:
        raise ResourceNotFoundError("Scenario", scenario_id)
    assert_project_owner(db, item.project_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    item.origin = "manual"  # keep human edits when the analysis is re-run
    db.commit()
    db.refresh(item)
    return ScenarioRead.model_validate(item)
