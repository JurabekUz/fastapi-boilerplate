"""
src/admin/resources/users.py

FastAdmin resource registration for the User model.
This file configures what is visible and editable in the /admin GUI panel.

FastAdmin docs: https://fastadmin.dev
"""

import uuid

from fastadmin import TortoiseModelAdmin, register

from src.common.security import hash_password, verify_password
from src.modules.user.models import User, UserRole


@register(User)
class UserAdmin(TortoiseModelAdmin):
    """
    Admin panel configuration for the User model.

    list_display:  Columns shown in the admin list view.
    exclude:       Fields hidden from the admin editor (e.g. sensitive data).
    search_fields: Enables the admin search box to filter by these fields.
    list_filter:   Sidebar filters in the admin list view.
    """
    list_display = ("id", "full_name", "email", "role", "is_active", "created_at")

    # Never expose the raw hash in the admin editor
    exclude = ("hashed_password",)

    search_fields = ("full_name", "email")
    list_filter = ("role", "is_active")

    async def authenticate(self, email: str, password: str) -> uuid.UUID | int | None:
        """
        Called by fastadmin when logging into the /admin panel.
        Only SUPER_ADMIN users are allowed to access the admin GUI.

        Returns the user's id on success, None on failure.
        """
        user = await User.get_or_none(email=email)
        if not user or not user.is_active:
            return None

        # Restrict admin panel access to super admins only
        if user.role != UserRole.SUPER_ADMIN:
            return None

        if not verify_password(password, user.hashed_password):
            return None

        return user.id

    async def change_password(self, user_id: uuid.UUID | int, password: str) -> None:
        """
        Called by fastadmin when setting a new password from the admin panel.
        Hashes the new password before saving.
        """
        user = await User.get_or_none(id=user_id)
        if not user:
            return
        user.hashed_password = hash_password(password)
        await user.save()
