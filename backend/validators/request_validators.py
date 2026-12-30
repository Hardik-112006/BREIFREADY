"""Deterministic validation helpers for quotes, vague terms, and project ownership."""

import re
from typing import List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.user import User

DEFAULT_VAGUE_WORDS = (
    "fast", "modern", "user-friendly", "asap", "soon", "scalable", "seamless", "easy", "simple",
    "nice", "robust", "flexible", "intuitive", "cheap", "etc", "and so on",
)


def assert_project_owner(db: Session, project_id: int, current_user: User) -> Project:
    """Verify a project exists and the user works on it as its creator or freelancer."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id '{project_id}' was not found.",
        )
    if not project.is_workspace_member(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this project.",
        )
    return project


def detect_vague_terms(text: str) -> List[str]:
    """Return deterministic list of common ambiguous terms found in text."""
    lowered = (text or "").lower()
    return [
        word for word in DEFAULT_VAGUE_WORDS if re.search(rf"(?<!\w){re.escape(word)}(?!\w)", lowered)
    ]
