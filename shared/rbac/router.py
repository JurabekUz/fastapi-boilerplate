from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from core.context import RequestContext
from shared.auth import require
from shared.pagination import Page, PageParams, page_params
from shared.rbac.dependencies import RoleServiceDep
from shared.rbac.permissions import RbacPermission
from shared.rbac.schemas import PermissionRead, RoleCreate, RoleFilters, RoleRead, RoleUpdate

router = APIRouter(tags=["Rollar va ruxsatlar"])

CanRead = Annotated[RequestContext, Depends(require(RbacPermission.READ))]
CanManage = Annotated[RequestContext, Depends(require(RbacPermission.MANAGE))]


@router.get("/permissions", response_model=list[PermissionRead])
async def list_permissions(ctx: CanRead, service: RoleServiceDep):
    return service.list_permissions(ctx)


@router.get("/roles", response_model=Page[RoleRead])
async def list_roles(
    ctx: CanRead,
    filters: Annotated[RoleFilters, Query()],
    params: Annotated[PageParams, Depends(page_params)],
    service: RoleServiceDep,
):
    return await service.list_roles(ctx, filters, params)


@router.post("/roles", response_model=RoleRead, status_code=status.HTTP_201_CREATED)
async def create_role(data: RoleCreate, ctx: CanManage, service: RoleServiceDep):
    return await service.create_role(ctx, data)


@router.get("/roles/{role_id}", response_model=RoleRead)
async def get_role(role_id: int, ctx: CanRead, service: RoleServiceDep):
    return await service.get_role(ctx, role_id)


@router.patch("/roles/{role_id}", response_model=RoleRead)
async def update_role(role_id: int, data: RoleUpdate, ctx: CanManage, service: RoleServiceDep):
    return await service.update_role(ctx, role_id, data)


@router.delete("/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(role_id: int, ctx: CanManage, service: RoleServiceDep) -> None:
    await service.delete_role(ctx, role_id)
