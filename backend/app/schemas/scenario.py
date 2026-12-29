"""Scenario stress questionnaire schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ScenarioCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    scenario_prompt: str = Field(..., min_length=5)
    edge_case_category: str = Field(default="general", max_length=100)
    available_options: Optional[str] = None
    client_decision: Optional[str] = None
    risk_level: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    status: str = Field(default="pending", max_length=50)


class ScenarioUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    scenario_prompt: Optional[str] = Field(default=None, min_length=5)
    edge_case_category: Optional[str] = Field(default=None, max_length=100)
    available_options: Optional[str] = None
    client_decision: Optional[str] = None
    risk_level: Optional[str] = Field(default=None, pattern="^(low|medium|high|critical)$")
    status: Optional[str] = Field(default=None, max_length=50)


class ScenarioRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    scenario_prompt: str
    edge_case_category: str
    available_options: Optional[str] = None
    client_decision: Optional[str] = None
    risk_level: str
    status: str
    origin: str
    created_at: datetime
    updated_at: datetime
