"""RealityCheck feasibility assessment schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FeasibilityCreate(BaseModel):
    estimated_budget: Optional[float] = Field(default=None, ge=0.0)
    client_budget: Optional[float] = Field(default=None, ge=0.0)
    estimated_weeks: Optional[int] = Field(default=None, ge=0)
    client_timeline_weeks: Optional[int] = Field(default=None, ge=0)
    feasibility_score: float = Field(default=0.0, ge=0.0, le=100.0)
    budget_assessment: Optional[str] = Field(default=None, max_length=50)
    timeline_assessment: Optional[str] = Field(default=None, max_length=50)
    feature_assessment: Optional[str] = Field(default=None, max_length=50)
    risk_summary: Optional[str] = None
    recommendations: Optional[str] = None
    status: str = Field(default="draft", max_length=50)


class FeasibilityUpdate(BaseModel):
    estimated_budget: Optional[float] = Field(default=None, ge=0.0)
    client_budget: Optional[float] = Field(default=None, ge=0.0)
    estimated_weeks: Optional[int] = Field(default=None, ge=0)
    client_timeline_weeks: Optional[int] = Field(default=None, ge=0)
    feasibility_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    risk_summary: Optional[str] = None
    recommendations: Optional[str] = None
    status: Optional[str] = Field(default=None, max_length=50)


class FeasibilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    estimated_budget: Optional[float] = None
    client_budget: Optional[float] = None
    estimated_weeks: Optional[int] = None
    client_timeline_weeks: Optional[int] = None
    feasibility_score: float
    budget_assessment: Optional[str] = None
    timeline_assessment: Optional[str] = None
    feature_assessment: Optional[str] = None
    risk_summary: Optional[str] = None
    recommendations: Optional[str] = None
    status: str
    origin: str
    created_at: datetime
    updated_at: datetime
