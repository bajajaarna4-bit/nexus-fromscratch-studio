from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    slug: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default="")
    confidence_threshold_high: float = Field(default=0.75, ge=0.0, le=1.0)
    confidence_threshold_medium: float = Field(default=0.50, ge=0.0, le=1.0)
    enable_web_fallback: bool = Field(default=True)


class WorkspaceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    confidence_threshold_high: float | None = Field(default=None, ge=0.0, le=1.0)
    confidence_threshold_medium: float | None = Field(default=None, ge=0.0, le=1.0)
    enable_web_fallback: bool | None = None


class WorkspaceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: str
    owner_id: str
    confidence_threshold_high: float
    confidence_threshold_medium: float
    enable_web_fallback: bool
    created_at: datetime


class WorkspaceMemberAdd(BaseModel):
    user_email: str
    role: str = Field(default="member", pattern="^(owner|admin|editor|viewer)$")
