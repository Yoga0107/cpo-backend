from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class AuditEvent(BaseModel):
    """DTO other domains use to report an auditable action."""

    action: str = Field(min_length=1, max_length=128, description="e.g. 'auth.login'")
    actor_id: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    outcome: Literal["success", "failure"] = "success"
    details: dict[str, Any] | None = None


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    occurred_at: datetime
    actor_id: str | None
    action: str
    resource_type: str | None
    resource_id: str | None
    outcome: str
    request_id: str | None
    details: dict[str, Any] | None
