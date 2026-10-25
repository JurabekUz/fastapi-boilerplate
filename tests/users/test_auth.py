from httpx import AsyncClient

from core.security import TokenType, create_token
from modules.users.permissions import UserPermission
from shared.audit.enums import ActorType, AuditAction
from shared.audit.models import AuditLog
from tests.factories import DEFAULT_PASSWORD, auth_headers, make_user


async def test_register_has_no_roles_or_superuser(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ali",
            "email": "ALI@Example.com",
            "password": "password123",
            "is_superuser": True,
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["email"] == "ali@example.com"
    assert body["is_superuser"] is False
    assert body["roles"] == []
    assert "hashed_password" not in body


async def test_register_duplicate_email_conflict(client: AsyncClient) -> None:
    await make_user(email="dup@example.com")
    response = await client.post(
        "/api/v1/auth/register",
        json={"full_name": "Dup", "email": "dup@example.com", "password": "password123"},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "EMAIL_TAKEN"


async def test_login_and_me_returns_permissions(client: AsyncClient) -> None:
    user = await make_user(email="me@example.com", permissions=[UserPermission.READ])
    login = await client.post(
        "/api/v1/auth/login", json={"email": "me@example.com", "password": DEFAULT_PASSWORD}
    )
    token = login.json()["access_token"]

    me = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["id"] == user.id
    assert me.json()["permissions"] == ["users.read"]

    log = await AuditLog.get(action=AuditAction.LOGIN, entity_id=str(user.id))
    assert (log.actor_type, log.actor_id) == (ActorType.USER, user.id)


async def test_login_wrong_password_is_anonymous_audit(client: AsyncClient) -> None:
    await make_user(email="x@example.com")
    response = await client.post(
        "/api/v1/auth/login", json={"email": "x@example.com", "password": "wrong-pass"}
    )
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"
    log = await AuditLog.get(action=AuditAction.LOGIN_FAILED)
    assert (log.actor_type, log.actor_id) == (ActorType.ANONYMOUS, None)


async def test_refresh_token_flow(client: AsyncClient) -> None:
    user = await make_user()
    response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": create_token(user.id, TokenType.REFRESH)}
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


async def test_refresh_token_cannot_be_used_as_access(client: AsyncClient) -> None:
    user = await make_user()
    refresh = create_token(user.id, TokenType.REFRESH)
    response = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {refresh}"})
    assert response.status_code == 401


async def test_inactive_user_token_rejected(client: AsyncClient) -> None:
    user = await make_user(is_active=False)
    assert (await client.get("/api/v1/users/me", headers=auth_headers(user))).status_code == 401


async def test_change_own_password(client: AsyncClient) -> None:
    user = await make_user(email="pw@example.com")
    headers = auth_headers(user)

    wrong = await client.post(
        "/api/v1/users/me/change-password",
        json={"current_password": "nope", "new_password": "NewPassword1"},
        headers=headers,
    )
    assert wrong.status_code == 400

    ok = await client.post(
        "/api/v1/users/me/change-password",
        json={"current_password": DEFAULT_PASSWORD, "new_password": "NewPassword1"},
        headers=headers,
    )
    assert ok.status_code == 200
    login = await client.post(
        "/api/v1/auth/login", json={"email": "pw@example.com", "password": "NewPassword1"}
    )
    assert login.status_code == 200
