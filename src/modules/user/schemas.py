"""
src/modules/user/schemas.py

Pydantic schemas for the User module.
These define the shape of request bodies and API responses.

Schema hierarchy:
  UserBase        ← shared fields
    ├── UserCreate    ← used for registration (adds password)
    ├── UserUpdate    ← used for admin updates (all optional)
    └── UserRead      ← used for API responses (excludes password)

Auth schemas:
  UserLogin, Token, TokenData

Query schemas:
  UserFilterParams  ← query params for list/search endpoints
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import UserRole


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------

class UserBase(BaseModel):
    """Shared fields reused by Create and Read schemas."""
    full_name: str = Field(..., example="John Doe")
    email: EmailStr = Field(..., example="john@example.com")
    role: UserRole = UserRole.CLIENT


# ---------------------------------------------------------------------------
# Write schemas (request bodies)
# ---------------------------------------------------------------------------

class UserCreate(UserBase):
    """
    Schema for creating a new user account.
    The password is validated here; the service layer handles hashing.
    """
    password: str = Field(..., min_length=8, example="strongpass123")


class UserUpdate(BaseModel):
    """
    Schema for admin-level user updates.
    All fields are optional — only provided fields are updated (PATCH semantics).
    """
    full_name: Optional[str] = Field(None, example="Jane Doe")
    email: Optional[EmailStr] = Field(None, example="jane@example.com")
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserProfileUpdate(BaseModel):
    """
    Schema for a user updating their own profile (self-service).
    Does NOT allow changing role or is_active — use UserUpdate for that.
    """
    full_name: Optional[str] = Field(None, example="Jane Doe")
    email: Optional[EmailStr] = Field(None, example="jane@example.com")


# ---------------------------------------------------------------------------
# Read schemas (API responses)
# ---------------------------------------------------------------------------

class UserRead(UserBase):
    """
    Response schema returned to API consumers.
    Inherits public fields from UserBase; hashed_password is intentionally excluded.
    """
    id: int
    is_active: bool
    created_at: datetime

    # Enables parsing from Tortoise ORM model instances
    model_config = ConfigDict(from_attributes=True)


class UserSelect(BaseModel):
    """
    Lightweight schema for dropdown/select inputs.
    Returns only id + full_name to minimize payload size.
    """
    id: int
    full_name: str

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Auth schemas
# ---------------------------------------------------------------------------

class UserLogin(BaseModel):
    """Request body for the login endpoint."""
    email: EmailStr = Field(..., example="john@example.com")
    password: str = Field(..., min_length=8)


class Token(BaseModel):
    """JWT access token response returned after a successful login."""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Decoded token payload structure (used internally in dependencies.py)."""
    email: Optional[str] = None


# ---------------------------------------------------------------------------
# Filter / query params
# ---------------------------------------------------------------------------

class UserFilterParams(BaseModel):
    """
    Query parameters for filtering the user list.
    Use as a FastAPI Depends() in your endpoint:
        async def list_users(filters: UserFilterParams = Depends()):
    """
    q: Optional[str] = Field(None, description="Search by full_name or email")
    role: Optional[UserRole] = Field(None, description="Filter by role")
    is_active: Optional[bool] = Field(None, description="Filter by active status")
