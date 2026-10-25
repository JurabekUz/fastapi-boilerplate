from httpx import AsyncClient

from core.context import RequestContext
from modules.users.permissions import UserPermission
from shared.audit import ActorType, AuditAction, diff
from shared.audit.dependencies import get_audit_service
from shared.audit.models import AuditLog
from shared.audit.permissions import AuditPermission
from tests.factories import auth_headers, make_user


def test_diff_only_changed_and_masks_secrets() -> None:
    before = {"name": "a", "email": "x", "hashed_password": "h1"}
    after = {"name": "a", "email": "y", "hashed_password": "h2"}
    assert diff(before, after) == {
        "email": {"old": "x", "new": "y"},
        "hashed_password": {"old": "***", "new": "***"},
    }


async def test_system_context_is_recorded_as_system() -> None:
    await get_audit_service().record(RequestContext.system(), AuditAction.UPDATE, "job", 1)
    log = await AuditLog.get(entity="job")
    assert (log.actor_type, log.actor_id, log.request_id) == (ActorType.SYSTEM, None, None)


async def test_audit_log_endpoint_requires_permission(client: AsyncClient) -> None:
    admin = await make_user(permissions=[UserPermission.DEACTIVATE])
    auditor = await make_user(permissions=[AuditPermission.READ])
    target = await make_user()
    await client.delete(f"/api/v1/users/{target.id}", headers=auth_headers(admin))

    assert (await client.get("/api/v1/audit-logs", headers=auth_headers(admin))).status_code == 403

    response = await client.get(
        "/api/v1/audit-logs", params={"entity": "user", "action": "delete"}, headers=auth_headers(auditor)
    )
    assert response.status_code == 200, response.text
    [item] = response.json()["items"]
    assert (item["actor_type"], item["actor_id"]) == ("user", admin.id)
