"""Question schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class QuestionCreate(BaseModel):
    requirement_id: Optional[int] = None
    question_text: str = Field(..., min_length=3)
    rationale: Optional[str] = None
    rank_order: int = Field(default=1, ge=1)
    answer_text: Optional[str] = None
    status: str = Field(default="unanswered", max_length=50)


class QuestionUpdate(BaseModel):
    question_text: Optional[str] = Field(default=None, min_length=3)
    rationale: Optional[str] = None
    rank_order: Optional[int] = Field(default=None, ge=1)
    answer_text: Optional[str] = None
    status: Optional[str] = Field(default=None, max_length=50)


class QuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    requirement_id: Optional[int] = None
    question_text: str
    rationale: Optional[str] = None
    rank_order: int
    answer_text: Optional[str] = None
    status: str
    origin: str
    created_at: datetime
    updated_at: datetime
