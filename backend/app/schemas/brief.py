"""BriefVersion schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class BriefVersionCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=250)
    content_markdown: str = Field(..., min_length=5)
    mutual_understanding_score: float = Field(default=0.0, ge=0.0, le=100.0)
    status: str = Field(default="draft", max_length=50)


class BriefVersionUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=250)
    content_markdown: Optional[str] = Field(default=None, min_length=5)
    mutual_understanding_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    status: Optional[str] = Field(default=None, max_length=50)


class BriefVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    version_number: int
    title: str
    content_markdown: str
    mutual_understanding_score: float
    is_locked: bool = False
    status: str
    created_at: datetime
    updated_at: datetime
