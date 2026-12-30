"""Schemas for the client page."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.project import ProjectRead


class FollowupAnswerIn(BaseModel):
    answer: str = Field(..., max_length=2000)


class ChangeRequestIn(BaseModel):
    description: str = Field(..., min_length=3, max_length=2000)

    @field_validator("description")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if len(value.strip()) < 3:
            raise ValueError("Describe the change.")
        return value.strip()


class ChangeDecisionIn(BaseModel):
    """The decision, with the estimate the client saw when they made it."""

    decision: str = Field(..., pattern="^(approved|rejected)$")
    impact_hours: float
    impact_cost: float
    impact_timeline_days: int


class PhaseStatusIn(BaseModel):
    status: str = Field(..., pattern="^(todo|in_progress|done)$")


class ClientDecisionIn(BaseModel):
    approver_name: str = Field(..., min_length=2, max_length=150)
    decision: str = Field(..., pattern="^(approved|changes_requested|rejected)$")
    comments: Optional[str] = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def changes_need_a_comment(self) -> "ClientDecisionIn":
        if self.decision == "changes_requested" and not (self.comments or "").strip():
            raise ValueError("Say what should change.")
        return self


class ProjectCard(ProjectRead):
    """A project as one of its two sides sees it on the dashboard."""

    my_role: Optional[str] = None
    is_owner: bool
    client_linked: bool
    freelancer_name: Optional[str] = None
    client_token: Optional[str] = None
    next_step: Dict[str, Any]
    steps: List[Dict[str, Any]]
    has_new_answers: bool
    has_brief: bool
    can_request_change: bool
    activity: List[Dict[str, Any]]
