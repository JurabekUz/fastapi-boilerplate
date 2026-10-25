from collections.abc import Iterable
from typing import Any

from shared.filters import apply_search
from shared.pagination import paginate
from shared.rbac.models import Role, RolePermission


class RoleRepository:
    async def create(self, data: dict[str, Any]) -> Role:
        return await Role.create(**data)

    async def get_by_id(self, role_id: int) -> Role | None:
        return await Role.get_or_none(id=role_id).prefetch_related("permissions")

    async def get_by_ids(self, role_ids: Iterable[int]) -> list[Role]:
        return await Role.filter(id__in=list(role_ids))

    async def name_exists(self, name: str, *, exclude_id: int | None = None) -> bool:
        query = Role.filter(name__iexact=name)
        if exclude_id is not None:
            query = query.exclude(id=exclude_id)
        return await query.exists()

    async def get_page(self, *, q: str | None, limit: int, offset: int) -> tuple[list[Role], int]:
        query = apply_search(Role.all(), q, "name").prefetch_related("permissions")
        return await paginate(query.order_by("name"), limit, offset)

    async def update(self, role: Role, data: dict[str, Any]) -> Role:
        role.update_from_dict(data)
        await role.save(update_fields=[*data.keys(), "updated_at"])
        return role

    async def delete(self, role: Role) -> None:
        await role.delete()

    async def set_permissions(self, role: Role, codes: Iterable[str]) -> None:
        await RolePermission.filter(role_id=role.id).delete()
        await RolePermission.bulk_create([RolePermission(role_id=role.id, code=code) for code in codes])

    async def codes_for_roles(self, role_ids: Iterable[int]) -> set[str]:
        codes = await RolePermission.filter(role_id__in=list(role_ids)).values_list("code", flat=True)
        return {str(code) for code in codes}

    async def codes_for_user(self, user_id: int) -> set[str]:
        # `users` — User.roles M2M'ning teskari nomi; users modulini import qilmaymiz
        codes = await RolePermission.filter(role__users__id=user_id).distinct().values_list("code", flat=True)
        return {str(code) for code in codes}
