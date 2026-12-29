"""ScopeGuard approved scope and scope change schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ApprovedScopeCreate(BaseModel):
    scope_title: str = Field(..., min_length=2, max_length=250)
    scope_details: Optional[str] = None
    deliverables: Optional[str] = None
    baseline_hours: Optional[float] = Field(default=None, ge=0.0)
    baseline_cost: Optional[float] = Field(default=None, ge=0.0)
    status: str = Field(default="active", max_length=50)


class ApprovedScopeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    scope_title: str
    scope_details: Optional[str] = None
    deliverables: Optional[str] = None
    baseline_hours: Optional[float] = None
    baseline_cost: Optional[float] = None
    status: str
    created_at: datetime
    updated_at: datetime


class ScopeChangeCreate(BaseModel):
    scope_id: Optional[int] = None
    change_title: str = Field(..., min_length=2, max_length=250)
    description: Optional[str] = None
    impact_hours: float = Field(default=0.0, ge=0.0)
    impact_cost: float = Field(default=0.0, ge=0.0)
    impact_timeline_days: int = Field(default=0, ge=0)
    requested_by: Optional[str] = Field(default=None, max_length=150)
    status: str = Field(default="pending", max_length=50)


class ScopeChangeUpdate(BaseModel):
    change_title: Optional[str] = Field(default=None, min_length=2, max_length=250)
    description: Optional[str] = None
    impact_hours: Optional[float] = Field(default=None, ge=0.0)
    impact_cost: Optional[float] = Field(default=None, ge=0.0)
    impact_timeline_days: Optional[int] = Field(default=None, ge=0)
    status: Optional[str] = Field(default=None, max_length=50)


class ScopeChangeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    scope_id: Optional[int] = None
    change_title: str
    description: Optional[str] = None
    impact_hours: float
    impact_cost: float
    impact_timeline_days: int
    requested_by: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime
