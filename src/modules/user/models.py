"""
src/modules/user/models.py

Tortoise ORM model for the User entity.
This maps directly to the "users" table in PostgreSQL.

When adding new fields:
  1. Add the field definition here.
  2. Create a new aerich migration: poetry run aerich migrate --name <description>
  3. Apply it: poetry run aerich upgrade
"""

from enum import Enum

from tortoise import fields, models


class UserRole(str, Enum):
    """
    Defines all available user roles in the system.
    The role controls what API endpoints a user can access (see common/permissions.py).
    """
    SUPER_ADMIN = "superadmin"  # Full unrestricted access
    ADMIN = "admin"             # Can manage users and content
    MANAGER = "manager"         # Can view and edit operational data
    STAFF = "staff"             # Read/write limited to their scope
    CLIENT = "client"           # End-user with minimal access


class User(models.Model):
    """
    Core user model. Represents an authenticated account in the system.

    Fields:
        id              — Auto-incremented primary key.
        full_name       — Display name shown in the UI.
        email           — Unique login identifier.
        hashed_password — bcrypt hash stored in DB (never the plain password).
        role            — Determines access level via RoleChecker (see common/permissions.py).
        is_active       — Soft-disable flag; inactive users cannot log in.
        created_at      — Set automatically on creation.
        updated_at      — Updated automatically on every save.
    """
    id = fields.IntField(pk=True)
    full_name = fields.CharField(max_length=255)
    email = fields.CharField(max_length=255, unique=True, index=True)

    # Never expose this field through API schemas
    hashed_password = fields.CharField(max_length=255)

    role = fields.CharEnumField(UserRole, default=UserRole.CLIENT)

    # Use is_active=False for a soft-delete instead of removing the row
    is_active = fields.BooleanField(default=True)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "users"

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"
