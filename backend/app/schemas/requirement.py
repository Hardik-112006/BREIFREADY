"""Requirement schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class RequirementCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=250)
    description: Optional[str] = None
    category: str = Field(default="unclear", pattern="^(confirmed|unclear|missing)$")
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    status: str = Field(default="open", max_length=50)


class RequirementUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=250)
    description: Optional[str] = None
    category: Optional[str] = Field(default=None, pattern="^(confirmed|unclear|missing)$")
    priority: Optional[str] = Field(default=None, pattern="^(low|medium|high|critical)$")
    confidence_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    status: Optional[str] = Field(default=None, max_length=50)


class RequirementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: Optional[str] = None
    category: str
    priority: str
    confidence_score: float
    status: str
    origin: str
    created_at: datetime
    updated_at: datetime
