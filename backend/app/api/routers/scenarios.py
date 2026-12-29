"""ScenarioStress questionnaire CRUD API routes."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.project import Project
from app.models.requirement import Scenario
from app.schemas.scenario import ScenarioCreate, ScenarioRead, ScenarioUpdate

router = APIRouter(prefix="/projects/{project_id}/scenarios", tags=["Scenarios"])


@router.get("", response_model=List[ScenarioRead])
def list_scenarios(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[ScenarioRead]:
    """List edge-case stress scenarios for a project."""
    items = (
        db.query(Scenario)
        .filter(Scenario.project_id == project.id)
        .order_by(Scenario.id.asc())
        .all()
    )
    return [ScenarioRead.model_validate(item) for item in items]


@router.post("", response_model=ScenarioRead, status_code=status.HTTP_201_CREATED)
def create_scenario(
    payload: ScenarioCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ScenarioRead:
    """Create an edge-case stress scenario."""
    item = Scenario(project_id=project.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ScenarioRead.model_validate(item)


@router.patch("/{scenario_id}", response_model=ScenarioRead)
def update_scenario(
    scenario_id: int,
    payload: ScenarioUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> ScenarioRead:
    """Update a scenario or record a client decision."""
    item = (
        db.query(Scenario)
        .filter(Scenario.id == scenario_id, Scenario.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("Scenario", scenario_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    item.origin = "manual"  # keep human edits when the analysis is re-run
    db.commit()
    db.refresh(item)
    return ScenarioRead.model_validate(item)


@router.delete("/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scenario(
    scenario_id: int,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> None:
    """Delete a scenario."""
    item = (
        db.query(Scenario)
        .filter(Scenario.id == scenario_id, Scenario.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("Scenario", scenario_id)
    db.delete(item)
    db.commit()
