import pytest
from httpx import AsyncClient

from core.exceptions import DomainException, PermissionDeniedException
from modules.users.permissions import UserPermission
from shared.rbac.catalog import PermissionCatalog, PermissionEnum, catalog
from shared.rbac.dependencies import get_role_service
from shared.rbac.models import Role
from shared.rbac.permissions import RbacPermission
from shared.rbac.schemas import RoleCreate
from tests.factories import auth_headers, make_ctx, make_role, make_user


def test_catalog_contains_every_app_permission() -> None:
    codes = {p.value for p in catalog}
    assert {"users.create", "rbac.manage", "audit.read"} <= codes
    assert all(p.label for p in catalog)


def test_catalog_rejects_wrong_prefix_and_duplicates() -> None:
    class Bad(PermissionEnum):
        X = "other.x", "X"

    with pytest.raises(ValueError, match="boshlanishi"):
        PermissionCatalog().register("users", Bad)

    class Dup(PermissionEnum):
        CREATE = "users.create", "Takror"

    local = PermissionCatalog()
    local.register("users", UserPermission)
    with pytest.raises(ValueError, match="ikki marta"):
        local.register("users", Dup)


async def test_create_role_via_api(client: AsyncClient) -> None:
    manager = await make_user(permissions=[RbacPermission.MANAGE, RbacPermission.READ, UserPermission.READ])
    response = await client.post(
        "/api/v1/roles",
        json={"name": "Viewer", "permissions": ["users.read"]},
        headers=auth_headers(manager),
    )
    assert response.status_code == 201, response.text
    assert response.json()["permissions"] == ["users.read"]

    listed = await client.get("/api/v1/roles", headers=auth_headers(manager))
    assert "Viewer" in {r["name"] for r in listed.json()["items"]}


async def test_unknown_permission_rejected() -> None:
    with pytest.raises(DomainException) as exc:
        await get_role_service().create_role(
            make_ctx(is_superuser=True), RoleCreate(name="Typo", permissions={"users.craete"})
        )
    assert exc.value.code == "UNKNOWN_PERMISSION"


async def test_cannot_grant_permission_you_lack() -> None:
    ctx = make_ctx(RbacPermission.MANAGE)
    with pytest.raises(PermissionDeniedException) as exc:
        await get_role_service().create_role(ctx, RoleCreate(name="Boss", permissions={"users.create"}))
    assert exc.value.code == "PRIVILEGE_ESCALATION"


async def test_cannot_edit_stronger_role_or_delete_system_role() -> None:
    service = get_role_service()
    stronger = await make_role([UserPermission.CREATE])
    with pytest.raises(PermissionDeniedException):
        await service.delete_role(make_ctx(RbacPermission.MANAGE), stronger.id)

    system = await Role.create(name="Administrator", is_system=True)
    with pytest.raises(DomainException) as exc:
        await service.delete_role(make_ctx(is_superuser=True), system.id)
    assert exc.value.code == "SYSTEM_ROLE"


async def test_permissions_listing(client: AsyncClient) -> None:
    reader = await make_user(permissions=[RbacPermission.READ])
    response = await client.get("/api/v1/permissions", headers=auth_headers(reader))
    assert {"code": "users.read", "label": UserPermission.READ.label, "app": "users"} in response.json()
