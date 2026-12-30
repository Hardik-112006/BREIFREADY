"""ClientResponse and ApprovalRecord schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ClientResponseCreate(BaseModel):
    question_id: Optional[int] = None
    responder_name: str = Field(..., min_length=2, max_length=150)
    response_summary: str = Field(..., min_length=3)
    alignment_notes: Optional[str] = None
    understanding_rating: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    status: str = Field(default="submitted", max_length=50)


class ClientResponseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    question_id: Optional[int] = None
    responder_name: str
    response_summary: str
    alignment_notes: Optional[str] = None
    understanding_rating: Optional[float] = None
    status: str
    created_at: datetime
    updated_at: datetime


class ApprovalCreate(BaseModel):
    brief_version_id: int
    approver_id: Optional[int] = None
    approver_name: str = Field(..., min_length=2, max_length=150)
    approver_role: str = Field(default="client", pattern="^(client|developer|agency)$")
    decision: str = Field(default="approved", pattern="^(approved|changes_requested|rejected)$")
    comments: Optional[str] = None


class ApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    brief_version_id: int
    approver_id: Optional[int] = None
    approver_name: str
    approver_role: str
    decision: str
    source: str = "recorded_by_freelancer"
    comments: Optional[str] = None
    approved_at: Optional[datetime] = None
    status: str
    created_at: datetime
    updated_at: datetime
