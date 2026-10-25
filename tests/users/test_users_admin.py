from httpx import AsyncClient

from modules.users.permissions import UserPermission as P
from shared.audit.enums import AuditAction
from shared.audit.models import AuditLog
from shared.rbac.permissions import RbacPermission
from tests.factories import auth_headers, make_role, make_user


async def test_user_without_permission_is_forbidden(client: AsyncClient) -> None:
    response = await client.get("/api/v1/users", headers=auth_headers(await make_user()))
    assert response.status_code == 403
    assert response.json()["code"] == "PERMISSION_DENIED"


async def test_list_with_filters_and_pagination(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.READ])
    staff = await make_role([], name="Staff")
    for _ in range(3):
        user = await make_user()
        await user.roles.add(staff)

    response = await client.get(
        "/api/v1/users",
        params={"role_id": staff.id, "size": 2, "ordering": "-email"},
        headers=auth_headers(admin),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["total"], body["pages"], len(body["items"])) == (3, 2, 2)
    assert body["items"][0]["roles"] == [{"id": staff.id, "name": "Staff"}]


async def test_invalid_ordering_rejected(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.READ])
    response = await client.get(
        "/api/v1/users", params={"ordering": "hashed_password"}, headers=auth_headers(admin)
    )
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_ORDERING"


async def test_cannot_grant_role_with_permissions_you_lack(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.CREATE, P.ASSIGN_ROLES])
    powerful = await make_role([RbacPermission.MANAGE])
    response = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Evil",
            "email": "evil@example.com",
            "password": "password123",
            "role_ids": [powerful.id],
        },
        headers=auth_headers(admin),
    )
    assert response.status_code == 403
    assert response.json()["code"] == "PRIVILEGE_ESCALATION"


async def test_create_with_grantable_role(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.CREATE, P.ASSIGN_ROLES, P.READ])
    viewer = await make_role([P.READ], name="Viewer")
    response = await client.post(
        "/api/v1/users",
        json={
            "full_name": "New",
            "email": "new@example.com",
            "password": "password123",
            "role_ids": [viewer.id],
        },
        headers=auth_headers(admin),
    )
    assert response.status_code == 201, response.text
    assert response.json()["roles"] == [{"id": viewer.id, "name": "Viewer"}]


async def test_cannot_manage_more_privileged_user(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.UPDATE])
    stronger = await make_user(permissions=[P.UPDATE, P.DEACTIVATE])
    root = await make_user(is_superuser=True)
    headers = auth_headers(admin)

    for target in (stronger, root):
        response = await client.patch(
            f"/api/v1/users/{target.id}", json={"full_name": "Hacked"}, headers=headers
        )
        assert response.status_code == 403
        assert response.json()["code"] == "PRIVILEGE_ESCALATION"


async def test_assign_roles_writes_audit_diff(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.ASSIGN_ROLES, P.READ])
    viewer = await make_role([P.READ])
    target = await make_user()

    response = await client.put(
        f"/api/v1/users/{target.id}/roles", json={"role_ids": [viewer.id]}, headers=auth_headers(admin)
    )
    assert response.status_code == 200, response.text

    log = await AuditLog.get(action=AuditAction.UPDATE, entity="user", entity_id=str(target.id))
    assert log.actor_id == admin.id
    assert log.changes == {"role_ids": {"old": [], "new": [viewer.id]}}
    assert log.request_id


async def test_update_audits_only_changed_fields(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.UPDATE])
    target = await make_user()
    await client.patch(
        f"/api/v1/users/{target.id}",
        json={"full_name": "Renamed", "email": target.email},
        headers=auth_headers(admin),
    )
    log = await AuditLog.get(action=AuditAction.UPDATE, entity_id=str(target.id))
    assert log.changes == {"full_name": {"old": target.full_name, "new": "Renamed"}}


async def test_deactivate_and_self_protection(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.DEACTIVATE, P.READ])
    target = await make_user()
    headers = auth_headers(admin)

    assert (await client.delete(f"/api/v1/users/{target.id}", headers=headers)).status_code == 204
    assert (await client.get(f"/api/v1/users/{target.id}", headers=headers)).json()["is_active"] is False

    self_delete = await client.delete(f"/api/v1/users/{admin.id}", headers=headers)
    assert self_delete.status_code == 400
    assert self_delete.json()["code"] == "SELF_MODIFICATION"


async def test_set_password_is_audited_without_secret(client: AsyncClient) -> None:
    admin = await make_user(permissions=[P.SET_PASSWORD])
    target = await make_user()
    response = await client.post(
        f"/api/v1/users/{target.id}/set-password",
        json={"new_password": "BrandNew123"},
        headers=auth_headers(admin),
    )
    assert response.status_code == 200
    log = await AuditLog.get(action=AuditAction.PASSWORD_CHANGE, entity_id=str(target.id))
    assert "BrandNew123" not in str(log.changes)
