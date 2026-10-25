from collections.abc import Iterable
from enum import StrEnum
from itertools import count

from core.context import RequestContext
from core.security import TokenType, create_token, hash_password
from modules.users.models import User
from shared.rbac.models import Role, RolePermission

DEFAULT_PASSWORD = "Secret123!"
_seq = count(1)


async def make_role(permissions: Iterable[StrEnum] = (), *, name: str | None = None) -> Role:
    role = await Role.create(name=name or f"Role {next(_seq)}")
    await RolePermission.bulk_create([RolePermission(role_id=role.id, code=p.value) for p in permissions])
    return role


async def make_user(
    *,
    permissions: Iterable[StrEnum] = (),
    is_superuser: bool = False,
    email: str | None = None,
    password: str = DEFAULT_PASSWORD,
    is_active: bool = True,
) -> User:
    """`permissions` berilsa — shu ruxsatli yangi rol yaratib biriktiriladi."""
    n = next(_seq)
    user = await User.create(
        full_name=f"User {n}",
        email=email or f"user{n}@example.com",
        hashed_password=hash_password(password),
        is_superuser=is_superuser,
        is_active=is_active,
    )
    if permissions := list(permissions):
        await user.roles.add(await make_role(permissions))
    return user


def make_ctx(*permissions: StrEnum, user_id: int | None = 1, is_superuser: bool = False) -> RequestContext:
    """Servisni HTTP'siz test qilish uchun."""
    return RequestContext(
        user_id=user_id,
        permissions=frozenset(p.value for p in permissions),
        is_superuser=is_superuser,
    )


def auth_headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_token(user.id, TokenType.ACCESS)}"}
