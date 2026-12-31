"""Authentication and user profile schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(default="developer", pattern="^(developer|freelancer|agency|client)$")
    organization: Optional[str] = Field(default=None, max_length=150)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    organization: Optional[str] = Field(default=None, max_length=150)
    role: Optional[str] = Field(default=None, pattern="^(developer|freelancer|agency|client)$")
    skills: Optional[List[str]] = None
    min_budget: Optional[int] = Field(default=None, ge=0, le=1_000_000_000)
    is_available: Optional[bool] = None

    @field_validator("skills")
    @classmethod
    def known_skills(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        from app.services.matching import SKILLS

        if value and (unknown := set(value) - set(SKILLS)):
            raise ValueError(f"Unknown skill: {', '.join(sorted(unknown))}")
        return None if value is None else [key for key in SKILLS if key in value]

    @field_validator("is_available")
    @classmethod
    def available_is_yes_or_no(cls, value: Optional[bool]) -> bool:
        if value is None:
            raise ValueError("Choose yes or no.")
        return value


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: str
    organization: Optional[str] = None
    is_active: bool
    status: str
    skills: Optional[List[str]] = None
    min_budget: Optional[int] = None
    is_available: bool = True
    created_at: datetime
    updated_at: datetime


class FreelancerOption(BaseModel):
    """What other users may see about a freelancer. No email or account details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    role: str
    organization: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @model_validator(mode="after")
    def passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class MessageResponse(BaseModel):
    message: str
