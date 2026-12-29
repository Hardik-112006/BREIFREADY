"""Evidence schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class EvidenceCreate(BaseModel):
    requirement_id: Optional[int] = None
    quote_text: str = Field(..., min_length=2)
    source_reference: Optional[str] = Field(default=None, max_length=255)
    vague_terms: Optional[str] = None
    has_contradiction: bool = False
    validation_notes: Optional[str] = None
    status: str = Field(default="pending", max_length=50)


class EvidenceUpdate(BaseModel):
    requirement_id: Optional[int] = None
    quote_text: Optional[str] = Field(default=None, min_length=2)
    source_reference: Optional[str] = Field(default=None, max_length=255)
    vague_terms: Optional[str] = None
    has_contradiction: Optional[bool] = None
    validation_notes: Optional[str] = None
    status: Optional[str] = Field(default=None, max_length=50)


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    requirement_id: Optional[int] = None
    quote_text: str
    source_reference: Optional[str] = None
    vague_terms: Optional[str] = None
    has_contradiction: bool
    validation_notes: Optional[str] = None
    status: str
    origin: str
    created_at: datetime
    updated_at: datetime
