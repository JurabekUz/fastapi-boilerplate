from httpx import AsyncClient

from modules.users.permissions import UserPermission
from tests.factories import auth_headers, make_user


async def test_validation_error_envelope(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/register", json={"email": "not-an-email"})
    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["code"] == "VALIDATION_ERROR"
    assert {detail["field"] for detail in body["details"]} >= {"email", "full_name", "password"}
    assert body["request_id"] == response.headers["X-Request-ID"]


async def test_not_found_envelope(client: AsyncClient) -> None:
    admin = await make_user(permissions=[UserPermission.READ])
    response = await client.get("/api/v1/users/999999", headers=auth_headers(admin))
    assert response.status_code == 404
    assert response.json()["code"] == "USER_NOT_FOUND"


async def test_missing_token_is_401(client: AsyncClient) -> None:
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_request_id_is_propagated(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"


async def test_unsafe_request_id_is_replaced(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"X-Request-ID": "bad id\n"})
    assert response.headers["X-Request-ID"] != "bad id\n"


async def test_ready_checks_database(client: AsyncClient) -> None:
    response = await client.get("/ready")
    assert response.json() == {"status": "ok"}
