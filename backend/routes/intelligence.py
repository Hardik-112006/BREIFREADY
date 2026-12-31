"""Analysis endpoints from the BriefReady API list. Mounted under both /api and /api/v1."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.brief import BriefVersion
from app.models.requirement import Requirement
from app.models.user import User
from app.schemas.approval import ApprovalRead
from app.schemas.brief import BriefVersionRead, BriefVersionUpdate
from app.schemas.discovery import (
    BriefApproveIn,
    BriefGenerateIn,
    ProjectRef,
    RealityCheckIn,
    ScopeAnalyzeIn,
    ValidateIn,
)
from app.schemas.question import QuestionRead
from app.schemas.requirement import RequirementRead
from app.schemas.scenario import ScenarioRead
from app.services import analysis, collaboration
from app.services.gemini_service import GeminiService, get_gemini_service
from validators.request_validators import assert_project_owner

router = APIRouter(tags=["Analysis"])


@router.post("/requirements/analyze")
def analyze_requirements(
    payload: ProjectRef, db: Session = Depends(get_db), user: User = Depends(get_current_user),
    gemini: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Send the final question set to the AI and store checked results."""
    project = assert_project_owner(db, payload.project_id, user)
    result = analysis.run_analysis(db, project, gemini)
    return {"project_id": project.id, "status": result.status, **result.summary, "gemini": gemini.status_report()}


@router.post("/requirements/validate")
def validate_requirements(
    payload: ValidateIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Check confirmed requirements against the client's exact words."""
    project = assert_project_owner(db, payload.project_id, user)
    return analysis.validate_requirements(db, project, payload.apply)


@router.get("/requirements/{requirement_id}", response_model=RequirementRead)
def get_requirement(
    requirement_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> RequirementRead:
    """Fetch one requirement."""
    item = db.get(Requirement, requirement_id)
    if item is None:
        raise ResourceNotFoundError("Requirement", requirement_id)
    assert_project_owner(db, item.project_id, user)
    return RequirementRead.model_validate(item)


@router.post("/questions/generate")
def generate_questions(
    payload: ProjectRef, db: Session = Depends(get_db), user: User = Depends(get_current_user),
    gemini: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Generate follow-up questions for gaps and conflicts."""
    project = assert_project_owner(db, payload.project_id, user)
    out = analysis.generate_questions(db, project, gemini)
    return {**out, "items": [QuestionRead.model_validate(q) for q in out["items"]]}


@router.post("/scenarios/analyze")
def analyze_scenarios(
    payload: ProjectRef, db: Session = Depends(get_db), user: User = Depends(get_current_user),
    gemini: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Generate edge cases with multiple-choice options."""
    project = assert_project_owner(db, payload.project_id, user)
    out = analysis.generate_scenarios(db, project, gemini)
    return {**out, "items": [ScenarioRead.model_validate(s) for s in out["items"]]}


@router.post("/reality-check")
def reality_check(
    payload: RealityCheckIn, db: Session = Depends(get_db), user: User = Depends(get_current_user),
    gemini: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Advisory estimate compared with the client's budget and date."""
    project = assert_project_owner(db, payload.project_id, user)
    return analysis.reality_check(
        db, project, gemini, payload.client_budget, payload.client_timeline_weeks, payload.hourly_rate
    )


@router.post("/scope/analyze")
def analyze_scope(
    payload: ScopeAnalyzeIn, db: Session = Depends(get_db), user: User = Depends(get_current_user),
    gemini: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Compare a change request with the approved scope."""
    project = assert_project_owner(db, payload.project_id, user)
    return analysis.analyze_scope_change(
        db, project, gemini, payload.change_title, payload.change_description,
        payload.requested_by, payload.hourly_rate, payload.save,
    )


@router.post("/understanding-score")
def understanding_score(
    payload: ProjectRef, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Score agreement and compare client words with the developer's reading."""
    return analysis.understanding(db, assert_project_owner(db, payload.project_id, user))


def _owned_brief(brief_id: int, db: Session, user: User) -> BriefVersion:
    brief = db.get(BriefVersion, brief_id)
    if brief is None:
        raise ResourceNotFoundError("BriefVersion", brief_id)
    assert_project_owner(db, brief.project_id, user)
    return brief


@router.post("/brief/generate", response_model=BriefVersionRead, status_code=status.HTTP_201_CREATED)
def generate_brief(
    payload: BriefGenerateIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> BriefVersionRead:
    """Create a new brief version from checked data."""
    project = assert_project_owner(db, payload.project_id, user)
    collaboration.require_step2_unlocked(project)
    return BriefVersionRead.model_validate(analysis.generate_brief(db, project, payload.title))


@router.get("/brief/{brief_id}", response_model=BriefVersionRead)
def get_brief(brief_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> BriefVersionRead:
    """Fetch one brief version."""
    return BriefVersionRead.model_validate(_owned_brief(brief_id, db, user))


@router.put("/brief/{brief_id}", response_model=BriefVersionRead)
def edit_brief(
    brief_id: int, payload: BriefVersionUpdate, db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> BriefVersionRead:
    """Edit a draft. Versions the client has seen are locked."""
    brief = _owned_brief(brief_id, db, user)
    return BriefVersionRead.model_validate(
        analysis.update_brief(db, brief, payload.model_dump(exclude_unset=True))
    )


@router.post("/brief/{brief_id}/approve", response_model=ApprovalRead, status_code=status.HTTP_201_CREATED)
def approve_brief(
    brief_id: int, payload: BriefApproveIn, db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApprovalRead:
    """Record a decision. Approval locks the confirmed requirements as the scope baseline."""
    brief = _owned_brief(brief_id, db, user)
    data = {"brief_version_id": brief.id, **payload.model_dump()}
    return ApprovalRead.model_validate(collaboration.decide(db, brief.project, user, data))


@router.post("/workflow/run")
def run_workflow(
    project_id: int = Query(...), db: Session = Depends(get_db), user: User = Depends(get_current_user),
    gemini: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Run every agent, then generate a brief."""
    project = assert_project_owner(db, project_id, user)
    result = analysis.run_analysis(db, project, gemini)
    brief_id = analysis.generate_brief(db, project).id if result.validation.items else None
    if collaboration.role_in(project, user) == collaboration.CLIENT:
        collaboration.publish_client_run(db, project, brief_id)
    return {
        "project_id": project.id, "workflow_stage": result.workflow_stage,
        "executed_agents": result.executed_agents, "summary": result.summary, "status": result.status,
        "brief_id": brief_id, "gemini": gemini.status_report(),
    }
