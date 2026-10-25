from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from shared.rbac.schemas import RoleBrief

FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=255)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


# --- Auth ---


class RegisterRequest(BaseModel):
    full_name: FullName
    email: Email
    password: Password


class LoginRequest(BaseModel):
    email: Email
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105


# --- Users ---


class UserCreate(BaseModel):
    full_name: FullName
    email: Email
    password: Password
    role_ids: set[int] = Field(default_factory=set)


class UserUpdate(BaseModel):
    full_name: FullName | None = None
    email: Email | None = None
    is_active: bool | None = None


class RolesAssign(BaseModel):
    role_ids: set[int]


class ProfileUpdate(BaseModel):
    full_name: FullName | None = None
    email: Email | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: Password


class PasswordSet(BaseModel):
    new_password: Password


class UserRead(BaseModel):
    id: int
    full_name: str
    email: str
    is_active: bool
    is_superuser: bool
    roles: list[RoleBrief]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MeRead(UserRead):
    """Frontend UI'ni ruxsatlarga qarab ko'rsatishi uchun."""

    permissions: list[str]


class UserFilters(BaseModel):
    q: str | None = Field(None, description="Ism yoki email bo'yicha qidiruv")
    role_id: int | None = None
    is_active: bool | None = None
    ordering: str | None = Field(None, description="created_at, full_name, email (oldiga `-` — kamayish)")
