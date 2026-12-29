"""Schemas for discovery and analysis endpoints."""

from typing import List, Optional

from pydantic import BaseModel, Field


class AnswerIn(BaseModel):
    options: List[str] = Field(..., min_length=1, max_length=8)
    detail: Optional[str] = Field(default=None, max_length=2000)


class ProjectRef(BaseModel):
    project_id: int


class ValidateIn(ProjectRef):
    apply: bool = Field(default=False, description="Move unsupported requirements to 'unclear'.")


class RealityCheckIn(ProjectRef):
    client_budget: Optional[float] = Field(default=None, gt=0)
    client_timeline_weeks: Optional[int] = Field(default=None, ge=0, le=520)
    hourly_rate: Optional[float] = Field(default=None, gt=0)


class ScopeAnalyzeIn(ProjectRef):
    change_title: Optional[str] = Field(default=None, min_length=2, max_length=250)
    change_description: str = Field(..., min_length=3, max_length=5000)
    requested_by: Optional[str] = Field(default=None, max_length=150)
    hourly_rate: Optional[float] = Field(default=None, gt=0)
    save: bool = Field(default=False, description="Log the change as a pending request.")


class BriefGenerateIn(ProjectRef):
    title: Optional[str] = Field(default=None, min_length=2, max_length=250)


class BriefApproveIn(BaseModel):
    approver_name: str = Field(..., min_length=2, max_length=150)
    approver_role: str = Field(default="client", pattern="^(client|developer|agency)$")
    decision: str = Field(default="approved", pattern="^(approved|changes_requested|rejected)$")
    comments: Optional[str] = None
