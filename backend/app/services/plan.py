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


def _phase_items(phase: Dict[str, Any]) -> List[Dict[str, Any]]:
    tasks = phase.get("tasks") or []
    if tasks:
        return tasks
    return phase.get("work") or []


def plan_stats(plan: Optional[DevelopmentPlan]) -> Dict[str, Any]:
    """Compute completed, pending, total tasks and overall completion."""
    if plan is None or not plan.phases:
        return {
            "total_tasks": 0,
            "completed_tasks": 0,
            "pending_tasks": 0,
            "progress_percent": 0,
            "all_completed": False,
        }
    total = 0
    completed = 0
    all_phases_done = True
    for phase in plan.phases:
        p_status = phase.get("status", TODO)
        if p_status != DONE:
            all_phases_done = False
        items = _phase_items(phase)
        if not items:
            total += 1
            if p_status == DONE:
                completed += 1
        else:
            for item in items:
                total += 1
                if item.get("done", p_status == DONE):
                    completed += 1
    pct = round(100 * completed / total) if total else 0
    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "pending_tasks": max(0, total - completed),
        "progress_percent": pct,
        "all_completed": total > 0 and completed == total and all_phases_done,
    }


def is_plan_completed(project: Project) -> bool:
    """Return True only when a Build Plan exists and every task and milestone is completed."""
    return bool(project.development_plan and plan_stats(project.development_plan)["all_completed"])


def set_phase_status(db: Session, project: Project, key: str, status: str) -> None:
    """The freelancer reports progress. The client sees it on their page."""
    plan = project.development_plan
    if plan is None or key not in {p["key"] for p in plan.phases}:
        raise ResourceNotFoundError("Phase", key)
    now = utc_now().isoformat()
    updated_phases = []
    for p in plan.phases:
        if p["key"] != key:
            updated_phases.append(p)
            continue
        new_p = {**p, "status": status, "changed_at": now}
        if status in (DONE, TODO):
            flag = status == DONE
            if new_p.get("tasks"):
                new_p["tasks"] = [{**t, "done": flag} for t in new_p["tasks"]]
            if new_p.get("work"):
                new_p["work"] = [{**w, "done": flag} for w in new_p["work"]]
        updated_phases.append(new_p)
    plan.phases = updated_phases
    db.commit()


def set_task_status(db: Session, project: Project, key: str, task_index: int, done: bool) -> None:
    """Toggle an individual task inside a Build Plan phase and sync the phase status."""
    plan = project.development_plan
    if plan is None or key not in {p["key"] for p in plan.phases}:
        raise ResourceNotFoundError("Phase", key)
    now = utc_now().isoformat()
    updated_phases = []
    for p in plan.phases:
        if p["key"] != key:
            updated_phases.append(p)
            continue
        field = "tasks" if (p.get("tasks") or []) else "work"
        items = list(p.get(field) or [])
        if task_index < 0 or task_index >= len(items):
            raise ResourceNotFoundError("Task", task_index)
        items[task_index] = {**items[task_index], "done": bool(done)}
        done_count = sum(1 for item in items if item.get("done", p.get("status") == DONE))
        new_status = DONE if done_count == len(items) else IN_PROGRESS if done_count > 0 else TODO
        updated_phases.append({**p, field: items, "status": new_status, "changed_at": now})
    plan.phases = updated_phases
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
        stats = plan_stats(plan)
        enriched_phases = []
        for p in plan.phases:
            p_status = p.get("status", TODO)
            tasks = [{**t, "done": t.get("done", p_status == DONE)} for t in (p.get("tasks") or [])]
            work = [{**w, "done": w.get("done", p_status == DONE)} for w in (p.get("work") or [])]
            enriched_phases.append({"status": p_status, **p, "tasks": tasks, "work": work})
        data["plan"] = {
            "phases": enriched_phases,
            "total_hours": plan.total_hours,
            "total_weeks": plan.total_weeks,
            "source": plan.source,
            "outdated": is_outdated(project),
            "updated_at": plan.updated_at,
            **stats,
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
