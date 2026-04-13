"""
src/modules/user/router.py

HTTP route definitions for the User module.
Routers are thin — they only handle request/response shape.
All business logic is delegated to UserService.

Two routers are exported:
  auth_router  — public endpoints (register, login)
  user_router  — protected endpoints (require a valid JWT via get_current_user)
"""

from fastapi import APIRouter, Depends, status

from src.common.schemas import PageParams

from .dependencies import get_current_user
from .models import User
from .repository import UserRepository
from .schemas import (
    Token,
    UserCreate,
    UserFilterParams,
    UserLogin,
    UserProfileUpdate,
    UserRead,
)
from .services import UserService

# Public routes — no authentication required
auth_router = APIRouter(tags=["Authentication"])

# Protected routes — all endpoints require a valid JWT token
user_router = APIRouter(
    dependencies=[Depends(get_current_user)],
    tags=["Users"],
)


def get_user_service() -> UserService:
    """
    Dependency factory that creates a UserService with a fresh UserRepository.
    Called automatically by FastAPI's Depends() system on each request.
    """
    return UserService(UserRepository())


# ---------------------------------------------------------------------------
# Public: Auth
# ---------------------------------------------------------------------------

@auth_router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(
    user_in: UserCreate,
    service: UserService = Depends(get_user_service),
):
    """
    Creates a new user with the given credentials.
    Returns the created user (without the password).
    """
    return await service.register(user_in)


@auth_router.post(
    "/login",
    response_model=Token,
    summary="Login and receive a JWT access token",
)
async def login(
    login_in: UserLogin,
    service: UserService = Depends(get_user_service),
):
    """
    Authenticates the user by email + password.
    Returns a Bearer JWT token to use in subsequent requests.
    """
    return await service.login(login_in)


# ---------------------------------------------------------------------------
# Protected: Current user (self-service)
# ---------------------------------------------------------------------------

@user_router.get(
    "/me",
    response_model=UserRead,
    summary="Get the currently authenticated user's profile",
)
async def read_me(current_user: User = Depends(get_current_user)):
    """
    Returns the profile of the user associated with the provided JWT token.
    """
    return current_user


@user_router.put(
    "/me",
    response_model=UserRead,
    summary="Update the currently authenticated user's own profile",
)
async def update_me(
    user_update: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    """
    Allows a user to update their own full_name or email.
    Role and is_active cannot be changed here — use the admin router for that.
    """
    return await service.update_profile(current_user.id, user_update)
