"""
src/admin/router.py

Admin-only HTTP API endpoints.
All routes here require ADMIN or SUPER_ADMIN role (via allow_admin dependency).
Business logic is delegated to UserService — never call the repository directly here.

Routes provided:
  GET    /admin/users           — paginated, filterable user list
  GET    /admin/users/select    — lightweight dropdown data
  GET    /admin/users/{id}      — single user detail
  PUT    /admin/users/{id}      — update user (role, active status, etc.)
  DELETE /admin/users/{id}      — soft-delete user
  POST   /admin/users/{id}/change-password — change user password
"""

from fastapi import APIRouter, Depends, status

from src.common.permissions import allow_admin
from src.common.schemas import PageParams, PaginatedResponse
from src.modules.user.models import User
from src.modules.user.repository import UserRepository
from src.modules.user.schemas import UserFilterParams, UserRead, UserSelect, UserUpdate
from src.modules.user.services import UserService

admin_router = APIRouter(tags=["Admin"])


def get_user_service() -> UserService:
    """Dependency factory — creates a fresh service instance per request."""
    return UserService(UserRepository())


@admin_router.get(
    "/users",
    response_model=PaginatedResponse[UserRead],
    summary="[Admin] List all users with search, filter, and pagination",
)
async def admin_list_users(
    page_params: PageParams = Depends(),
    filter_params: UserFilterParams = Depends(),
    _current_admin: User = Depends(allow_admin),
    service: UserService = Depends(get_user_service),
):
    """Returns a paginated list of all users. Supports search and role/active filters."""
    return await service.list_users(page_params, filter_params)


@admin_router.get(
    "/users/select",
    response_model=list[UserSelect],
    summary="[Admin] Dropdown user list (id + name only)",
)
async def admin_select_users(
    q: str | None = None,
    _current_admin: User = Depends(allow_admin),
    service: UserService = Depends(get_user_service),
):
    """Returns a minimal id+full_name list for use in dropdown/autocomplete inputs."""
    return await service.get_select(q=q)


@admin_router.get(
    "/users/{user_id}",
    response_model=UserRead,
    summary="[Admin] Get a single user by ID",
)
async def admin_get_user(
    user_id: int,
    _current_admin: User = Depends(allow_admin),
    service: UserService = Depends(get_user_service),
):
    """Fetches a single user by their numeric ID. Returns 404 if not found."""
    return await service.get_by_id(user_id)


@admin_router.put(
    "/users/{user_id}",
    response_model=UserRead,
    summary="[Admin] Update user data (role, email, active status, etc.)",
)
async def admin_update_user(
    user_id: int,
    user_update: UserUpdate,
    _current_admin: User = Depends(allow_admin),
    service: UserService = Depends(get_user_service),
):
    """Partially updates a user. Only fields present in the request body are changed."""
    return await service.update_user(user_id, user_update)


@admin_router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="[Admin] Soft-delete a user (sets is_active=False)",
)
async def admin_delete_user(
    user_id: int,
    _current_admin: User = Depends(allow_admin),
    service: UserService = Depends(get_user_service),
):
    """
    Soft-deletes a user — does NOT remove the database row.
    Sets is_active=False and the user can no longer log in.
    """
    await service.delete_user(user_id)


@admin_router.post(
    "/users/{user_id}/change-password",
    status_code=status.HTTP_200_OK,
    summary="[Admin] Set a new password for any user",
)
async def admin_change_password(
    user_id: int,
    new_password: str,
    _current_admin: User = Depends(allow_admin),
    service: UserService = Depends(get_user_service),
):
    """
    Allows an admin to reset any user's password.
    The new password is hashed before saving — never stored in plain text.
    """
    await service.change_password(user_id, new_password)
    return {"message": "Password updated successfully."}
