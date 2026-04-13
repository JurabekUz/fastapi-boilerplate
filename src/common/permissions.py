"""
src/common/permissions.py

Role-based access control (RBAC) dependency classes.
Uses FastAPI's Depends() system to enforce authorization at the route level.

Usage in a router:
    from src.common.permissions import allow_admin, allow_manager

    @router.get("/admin-only")
    async def admin_view(current_user = Depends(allow_admin)):
        ...
"""

from fastapi import Depends, HTTPException, status

from src.modules.user.models import User, UserRole
from src.modules.user.dependencies import get_current_user


class RoleChecker:
    """
    A reusable callable dependency that enforces role requirements.
    SUPER_ADMIN always passes regardless of the allowed_roles list.

    Args:
        allowed_roles: List of UserRole values that are permitted access.
                       Pass an empty list [] to allow only SUPER_ADMIN.
    """

    def __init__(self, allowed_roles: list[UserRole]):
        self.allowed_roles = allowed_roles

    def __call__(self, user: User = Depends(get_current_user)) -> User:
        # Super admin bypasses all role checks — has unrestricted access
        if user.role == UserRole.SUPER_ADMIN:
            return user

        # Check if the user's role is within the allowed list
        if user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )

        return user


# ---------------------------------------------------------------------------
# Pre-built permission dependencies — import and use directly in routers
# ---------------------------------------------------------------------------

# Only SUPER_ADMIN can access
allow_super_admin = RoleChecker([])

# ADMIN and SUPER_ADMIN can access
allow_admin = RoleChecker([UserRole.ADMIN])

# ADMIN, MANAGER, and SUPER_ADMIN can access
allow_manager = RoleChecker([UserRole.ADMIN, UserRole.MANAGER])

# ADMIN, MANAGER, STAFF, and SUPER_ADMIN can access
allow_staff = RoleChecker([UserRole.ADMIN, UserRole.MANAGER, UserRole.STAFF])
