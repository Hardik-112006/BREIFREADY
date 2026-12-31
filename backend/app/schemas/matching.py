"""Schemas for matching requests."""

from typing import Optional

from pydantic import BaseModel, Field


class MatchRequestIn(BaseModel):
    freelancer_id: int
    message: Optional[str] = Field(default=None, max_length=1000)


class DeclineIn(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=500)
