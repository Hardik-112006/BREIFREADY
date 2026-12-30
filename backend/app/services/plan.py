"""Stores the development plan for an approved brief."""

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from agents.planner import PlannerAgent, PlannerInput
from app.core.config import get_settings
from app.core.exceptions import BriefReadyException, ResourceNotFoundError
from app.db.base import utc_now
from app.models.plan import DevelopmentPlan
from app.models.project import Project
from app.services.analysis import project_facts
from app.services.gemini_service import GeminiService

TODO, IN_PROGRESS, DONE = "todo", "in_progress", "done"


def _approved_brief(project: Project):
    approved = [b for b in project.brief_versions if b.status == "approved"]
    return max(approved, key=lambda b: b.version_number) if approved else None


def is_outdated(project: Project) -> bool:
    """The plan was made for another brief version, or for a different scope."""
    plan, brief = project.development_plan, _approved_brief(project)
    planned = {t["requirement"] for phase in plan.phases for t in phase["tasks"]}
    scope = {s.scope_title for s in project.approved_scopes if s.status == "active"}
    return brief is None or plan.brief_version_id != brief.id or planned != scope


def progress(project: Project) -> List[Dict[str, Any]]:
    """The phases as the client sees them: no hours, weeks or internal tasks."""
    plan = project.development_plan
    return [
        {"key": p["key"], "title": p["title"], "done_when": p["done_when"], "status": p.get("status", TODO),
         "changed_at": p.get("changed_at")}
        for p in (plan.phases if plan else [])
    ]


def set_phase_status(db: Session, project: Project, key: str, status: str) -> None:
    """The freelancer reports progress. The client sees it on their page."""
    plan = project.development_plan
    if plan is None or key not in {p["key"] for p in plan.phases}:
        raise ResourceNotFoundError("Phase", key)
    now = utc_now().isoformat()
    # A new list, because changes inside a JSON value are not noticed.
    plan.phases = [{**p, "status": status, "changed_at": now} if p["key"] == key else p for p in plan.phases]
    db.commit()


def _keep_progress(old: List[Dict[str, Any]], new: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Carry progress into a rebuilt plan. A finished phase that got new work is open again."""
    before = {p["key"]: p for p in old}
    kept = []
    for phase in new:
        past = before.get(phase["key"], {})
        status = past.get("status", TODO)
        had = {t["requirement"] for t in past.get("tasks", [])}
        if status == DONE and any(t["requirement"] not in had for t in phase["tasks"]):
            status = IN_PROGRESS
        kept.append({**phase, "status": status, "changed_at": past.get("changed_at")})
    return kept


def plan_view(project: Project, ai_error: Optional[str] = None) -> Dict[str, Any]:
    """The stored plan, and whether it still matches the approved brief."""
    plan, brief = project.development_plan, _approved_brief(project)
    data: Dict[str, Any] = {"approved_version": brief.version_number if brief else None, "plan": None}
    if plan:
        data["plan"] = {
            "phases": [{"status": TODO, **p} for p in plan.phases], "total_hours": plan.total_hours, "total_weeks": plan.total_weeks,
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
    plan.brief_version_id, plan.phases = brief_id, _keep_progress(plan.phases or [], out.phases)
    plan.total_hours, plan.total_weeks, plan.source = out.total_hours, out.total_weeks, out.source
    db.add(plan)
    db.commit()
    db.refresh(project)
    return plan_view(project, agent.error)
