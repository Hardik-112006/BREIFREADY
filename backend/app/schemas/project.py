"""Project and ProjectRequest schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    client_name: str = Field(..., min_length=2, max_length=150)
    client_email: Optional[EmailStr] = None
    summary: Optional[str] = None
    status: str = Field(default="draft", max_length=50)


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    client_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    client_email: Optional[EmailStr] = None
    summary: Optional[str] = None
    status: Optional[str] = Field(default=None, max_length=50)


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    title: str
    client_name: str
    client_email: Optional[str] = None
    summary: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime


class ProjectRequestCreate(BaseModel):
    source_type: str = Field(default="email", pattern="^(email|chat|document|meeting_notes|other)$")
    raw_content: str = Field(..., min_length=5)
    sender_name: Optional[str] = Field(default=None, max_length=150)


class ProjectRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    source_type: str
    raw_content: str
    sender_name: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime
