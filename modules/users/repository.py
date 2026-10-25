from collections.abc import Sequence
from typing import Any

from modules.users.models import User
from shared.filters import apply_ordering, apply_search
from shared.pagination import paginate
from shared.rbac.models import Role

ORDERING_FIELDS = ("created_at", "full_name", "email")


class UserRepository:
    async def create(self, data: dict[str, Any]) -> User:
        return await User.create(**data)

    async def get_by_id(self, user_id: int) -> User | None:
        return await User.get_or_none(id=user_id)

    async def get_detail(self, user_id: int) -> User | None:
        return await User.get_or_none(id=user_id).prefetch_related("roles")

    async def get_by_email(self, email: str) -> User | None:
        return await User.get_or_none(email=email)

    async def email_exists(self, email: str, *, exclude_id: int | None = None) -> bool:
        query = User.filter(email=email)
        if exclude_id is not None:
            query = query.exclude(id=exclude_id)
        return await query.exists()

    async def get_page(
        self,
        *,
        q: str | None,
        role_id: int | None,
        is_active: bool | None,
        ordering: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[User], int]:
        query = apply_search(User.all(), q, "full_name", "email")
        if role_id is not None:
            query = query.filter(roles__id=role_id)
        if is_active is not None:
            query = query.filter(is_active=is_active)
        query = apply_ordering(query, ordering, ORDERING_FIELDS).prefetch_related("roles")
        return await paginate(query, limit, offset)

    async def list_options(self, q: str | None, limit: int = 50) -> list[User]:
        query = apply_search(User.filter(is_active=True), q, "full_name", "email")
        return await query.order_by("full_name").limit(limit)

    async def update(self, user: User, data: dict[str, Any]) -> User:
        user.update_from_dict(data)
        await user.save(update_fields=[*data.keys(), "updated_at"])
        return user

    async def set_roles(self, user: User, roles: Sequence[Role]) -> None:
        await user.roles.clear()
        if roles:
            await user.roles.add(*roles)
