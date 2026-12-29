"""Workflow orchestration skeleton endpoint connecting API to the seven-agent layer."""

from typing import Any, Dict

from fastapi import APIRouter, Depends

from agents.orchestrator import OrchestratorAgent, OrchestratorInput
from app.api.deps import get_owned_project
from app.models.project import Project
from app.services.gemini_service import GeminiService, get_gemini_service

router = APIRouter(prefix="/projects/{project_id}/workflow", tags=["Workflow"])


@router.post("/run")
def trigger_workflow_placeholder(
    project: Project = Depends(get_owned_project),
    gemini_service: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Trigger the OrchestratorAgent placeholder for a project."""
    orchestrator = OrchestratorAgent(config={"gemini_configured": gemini_service.is_configured})
    raw_text = project.requests[0].raw_content if project.requests else (project.summary or "")
    result = orchestrator.run_workflow(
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
        "gemini": gemini_service.status_report(),
    }
