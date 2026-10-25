from collections.abc import Iterable
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

RoleName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]


def _codes(value: Any) -> Any:
    """ORM'dagi `role.permissions` (RolePermission obyektlari) → `["users.read", ...]`."""
    if isinstance(value, Iterable) and not isinstance(value, str | bytes):
        return sorted(getattr(item, "code", item) for item in value)
    return value


class PermissionRead(BaseModel):
    code: str
    label: str
    app: str


class RoleCreate(BaseModel):
    name: RoleName
    description: str | None = None
    permissions: set[str] = Field(default_factory=set)


class RoleUpdate(BaseModel):
    name: RoleName | None = None
    description: str | None = None
    permissions: set[str] | None = None


class RoleBrief(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class RoleRead(BaseModel):
    id: int
    name: str
    description: str | None
    is_system: bool
    permissions: Annotated[list[str], BeforeValidator(_codes)]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RoleFilters(BaseModel):
    q: str | None = Field(None, description="Nomi bo'yicha qidiruv")
