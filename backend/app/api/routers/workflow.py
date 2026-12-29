"""Project-scoped alias for the full workflow run."""

from typing import Any, Dict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.gemini_service import GeminiService, get_gemini_service
from routes.intelligence import run_workflow

router = APIRouter(prefix="/projects/{project_id}/workflow", tags=["Workflow"])


@router.post("/run")
def run_project_workflow(
    project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user),
    gemini: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Run every agent for a project, then generate a brief."""
    return run_workflow(project_id, db, user, gemini)
