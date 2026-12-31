"""Schemas for the client page."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

from app.schemas.project import ProjectRead


class FollowupAnswerIn(BaseModel):
    answer: str = Field(..., max_length=2000)
    selected_options: Optional[List[str]] = None
    comment: Optional[str] = Field(default=None, max_length=4000)


class FollowupSubmitIn(BaseModel):
    comments: Optional[str] = Field(default=None, max_length=4000)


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


class TaskStatusIn(BaseModel):
    done: bool


class ClientDecisionIn(BaseModel):
    approver_name: str = Field(..., min_length=2, max_length=150)
    decision: str = Field(..., pattern="^(approved|changes_requested|rejected)$")
    comments: Optional[str] = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def changes_need_a_comment(self) -> "ClientDecisionIn":
        if self.decision == "changes_requested" and not (self.comments or "").strip():
            raise ValueError("Say what should change.")
        return self


class ProjectSubmitIn(BaseModel):
    freelancer_id: Optional[int] = None


class DeliveryIn(BaseModel):
    website_url: HttpUrl

    @field_validator("website_url")
    @classmethod
    def http_or_https(cls, value: HttpUrl) -> HttpUrl:
        if value.scheme not in ("http", "https"):
            raise ValueError("Website URL must start with http:// or https://.")
        return value


class ProjectCard(ProjectRead):
    """A project as one of its two sides sees it on the dashboard."""

    my_role: Optional[str] = None
    is_owner: bool
    client_linked: bool
    freelancer_id: Optional[int] = None
    freelancer_name: Optional[str] = None
    client_token: Optional[str] = None
    pending_freelancer: Optional[str] = None
    can_find_freelancer: bool = False
    workflow_status: str = "Project Submitted"
    stage_gates: Dict[str, Any] = Field(default_factory=dict)
    question_round: int = 0
    step1_verified: bool = False
    followups_sent: bool = False
    followups_submitted: bool = False
    build_unlocked: bool = False
    scenario_tested: bool = False
    build_completed: bool = False
    build_completed_at: Optional[datetime] = None
    delivery_url: Optional[str] = None
    delivery_status: str = "pending"
    delivered_at: Optional[datetime] = None
    next_step: Dict[str, Any]
    steps: List[Dict[str, Any]]
    has_new_answers: bool
    has_brief: bool
    can_request_change: bool
    activity: List[Dict[str, Any]]
