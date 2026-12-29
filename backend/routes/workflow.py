"""Workflow orchestration placeholder routes under /api/workflow."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from agents.orchestrator import OrchestratorAgent, OrchestratorInput
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from services.gemini_service import GeminiService, get_gemini_service
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/workflow", tags=["Workflow (/api/workflow)"])


@router.post("/run")
def run_workflow_placeholder(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    gemini_service: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Trigger the seven-agent placeholder pipeline for an owned project."""
    project = assert_project_owner(db, project_id, current_user)
    orchestrator = OrchestratorAgent(config={"gemini_configured": gemini_service.is_configured})
    raw_text = project.requests[0].raw_content if project.requests else (project.summary or "")
    result = orchestrator.process_request(
        OrchestratorInput(
            project_id=project.id,
            raw_request=raw_text,
            metadata={"project_title": project.title},
        )
    )
    return {
        "project_id": result.project_id,
        "workflow_stage": result.workflow_stage,
        "executed_agents": result.executed_agents,
        "summary": result.summary,
        "status": result.status,
        "ai_implemented": False,
        "gemini": gemini_service.status_report(),
    }
