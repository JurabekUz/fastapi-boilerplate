from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from shared.audit.enums import ActorType, AuditAction


class AuditLogRead(BaseModel):
    id: int
    action: AuditAction
    entity: str
    entity_id: str | None
    actor_type: ActorType
    actor_id: int | None
    changes: dict[str, Any] | None
    request_id: str | None
    ip_address: str | None
    user_agent: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuditLogFilters(BaseModel):
    entity: str | None = None
    entity_id: str | None = None
    actor_id: int | None = None
    action: AuditAction | None = None
    from_date: date | None = None
    to_date: date | None = None
    ordering: str | None = Field(None, description="created_at, -created_at")
