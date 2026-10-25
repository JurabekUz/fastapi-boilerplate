from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from core.context import RequestContext
from core.schemas import ActionResponse, SelectOption
from modules.users.dependencies import UserServiceDep
from modules.users.permissions import UserPermission
from modules.users.schemas import (
    LoginRequest,
    MeRead,
    PasswordChange,
    PasswordSet,
    ProfileUpdate,
    RefreshRequest,
    RegisterRequest,
    RolesAssign,
    TokenPair,
    UserCreate,
    UserFilters,
    UserRead,
    UserUpdate,
)
from shared.auth import CurrentContext, require
from shared.pagination import Page, PageParams, page_params

auth_router = APIRouter(prefix="/auth", tags=["Auth"])
me_router = APIRouter(prefix="/users/me", tags=["Profil"])
users_router = APIRouter(prefix="/users", tags=["Foydalanuvchilar"])


CanRead = Annotated[RequestContext, Depends(require(UserPermission.READ))]


# --- Auth ---


@auth_router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, service: UserServiceDep):
    return await service.register(data)


@auth_router.post("/login", response_model=TokenPair)
async def login(data: LoginRequest, service: UserServiceDep):
    return await service.login(data)


@auth_router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshRequest, service: UserServiceDep):
    return await service.refresh(data.refresh_token)


# --- Profil (o'zi) ---


@me_router.get("", response_model=MeRead)
async def read_me(ctx: CurrentContext, service: UserServiceDep):
    return await service.get_me(ctx)


@me_router.patch("", response_model=UserRead)
async def update_me(data: ProfileUpdate, ctx: CurrentContext, service: UserServiceDep):
    return await service.update_profile(ctx, data)


@me_router.post("/change-password", response_model=ActionResponse)
async def change_my_password(data: PasswordChange, ctx: CurrentContext, service: UserServiceDep):
    await service.change_password(ctx, data)
    return ActionResponse(message="Parol o'zgartirildi")


# --- Boshqaruv ---


@users_router.get("", response_model=Page[UserRead])
async def list_users(
    ctx: CanRead,
    filters: Annotated[UserFilters, Query()],
    params: Annotated[PageParams, Depends(page_params)],
    service: UserServiceDep,
):
    return await service.list_users(ctx, filters, params)


@users_router.get("/options", response_model=list[SelectOption])
async def list_user_options(ctx: CanRead, service: UserServiceDep, q: str | None = None):
    return await service.list_options(ctx, q)


@users_router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreate,
    ctx: Annotated[RequestContext, Depends(require(UserPermission.CREATE))],
    service: UserServiceDep,
):
    return await service.create_user(ctx, data)


@users_router.get("/{user_id}", response_model=UserRead)
async def get_user(user_id: int, ctx: CanRead, service: UserServiceDep):
    return await service.get_user(ctx, user_id)


@users_router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: int,
    data: UserUpdate,
    ctx: Annotated[RequestContext, Depends(require(UserPermission.UPDATE))],
    service: UserServiceDep,
):
    return await service.update_user(ctx, user_id, data)


@users_router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_user(
    user_id: int,
    ctx: Annotated[RequestContext, Depends(require(UserPermission.DEACTIVATE))],
    service: UserServiceDep,
) -> None:
    await service.deactivate_user(ctx, user_id)


@users_router.put("/{user_id}/roles", response_model=UserRead)
async def assign_roles(
    user_id: int,
    data: RolesAssign,
    ctx: Annotated[RequestContext, Depends(require(UserPermission.ASSIGN_ROLES))],
    service: UserServiceDep,
):
    return await service.assign_roles(ctx, user_id, data.role_ids)


@users_router.post("/{user_id}/set-password", response_model=ActionResponse)
async def set_user_password(
    user_id: int,
    data: PasswordSet,
    ctx: Annotated[RequestContext, Depends(require(UserPermission.SET_PASSWORD))],
    service: UserServiceDep,
):
    await service.set_password(ctx, user_id, data.new_password)
    return ActionResponse(message="Parol o'rnatildi", id=user_id)


router = APIRouter()
router.include_router(auth_router)
# `/users/me` `/users/{user_id}`dan oldin ulanishi shart
router.include_router(me_router)
router.include_router(users_router)
