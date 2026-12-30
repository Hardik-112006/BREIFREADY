"""Stores the development plan for an approved brief."""

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from agents.planner import PlannerAgent, PlannerInput
from app.core.config import get_settings
from app.core.exceptions import BriefReadyException
from app.models.plan import DevelopmentPlan
from app.models.project import Project
from app.services.analysis import project_facts
from app.services.gemini_service import GeminiService


def _approved_brief(project: Project):
    approved = [b for b in project.brief_versions if b.status == "approved"]
    return max(approved, key=lambda b: b.version_number) if approved else None


def is_outdated(project: Project) -> bool:
    """The plan was made for another brief version, or before the scope grew."""
    plan, brief = project.development_plan, _approved_brief(project)
    return brief is None or plan.brief_version_id != brief.id or any(
        s.created_at > plan.updated_at for s in project.approved_scopes
    )


def plan_view(project: Project, ai_error: Optional[str] = None) -> Dict[str, Any]:
    """The stored plan, and whether it still matches the approved brief."""
    plan, brief = project.development_plan, _approved_brief(project)
    data: Dict[str, Any] = {"approved_version": brief.version_number if brief else None, "plan": None}
    if plan:
        data["plan"] = {
            "phases": plan.phases, "total_hours": plan.total_hours, "total_weeks": plan.total_weeks,
            "source": plan.source, "outdated": is_outdated(project),
            "updated_at": plan.updated_at,
        }
        data["ai_error"] = ai_error
    return data


def build_plan(db: Session, project: Project, gemini: GeminiService) -> Dict[str, Any]:
    """Create or replace the plan. Work is planned only after the client approves."""
    brief = _approved_brief(project)
    if brief is None:
        raise BriefReadyException("The client has to approve the brief before work is planned.", 409)
    payload = PlannerInput(
        project_id=project.id,
        requirements=[s.scope_title for s in sorted(project.approved_scopes, key=lambda s: s.id) if s.status == "active"],
        facts=project_facts(project), feature_count=len(project.requirements),
        weekly_hours=get_settings().WEEKLY_HOURS,
    )
    brief_id = brief.id
    db.commit()  # do not hold a transaction open during the AI call
    agent = PlannerAgent({"gemini": gemini})
    out = agent.build_plan(payload)
    plan = project.development_plan or DevelopmentPlan(project_id=project.id)
    plan.brief_version_id, plan.phases = brief_id, out.phases
    plan.total_hours, plan.total_weeks, plan.source = out.total_hours, out.total_weeks, out.source
    db.add(plan)
    db.commit()
    db.refresh(project)
    return plan_view(project, agent.error)
