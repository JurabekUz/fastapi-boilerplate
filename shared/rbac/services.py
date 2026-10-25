"""Rollar va ruxsatlar.

Privilege escalation qoidasi: aktyor faqat **o'zida bor** ruxsatlarni rolga qo'sha
oladi va faqat o'zidan kuchsizroq rolni tahrirlay oladi. Superuser cheklanmaydi.
"""

from collections.abc import Iterable
from typing import Any

from tortoise.transactions import in_transaction

from core.context import RequestContext
from core.exceptions import ConflictException, DomainException, NotFoundException, PermissionDeniedException
from shared.audit import AuditAction, AuditService, diff
from shared.pagination import Page, PageParams
from shared.rbac.catalog import catalog
from shared.rbac.models import Role
from shared.rbac.permissions import RbacPermission
from shared.rbac.repository import RoleRepository
from shared.rbac.schemas import PermissionRead, RoleCreate, RoleFilters, RoleRead, RoleUpdate

AUDIT_ENTITY = "role"


class RoleService:
    def __init__(self, repo: RoleRepository, audit: AuditService) -> None:
        self.repo = repo
        self.audit = audit

    # --- O'qish ---

    def list_permissions(self, ctx: RequestContext) -> list[PermissionRead]:
        ctx.require(RbacPermission.READ)
        return [PermissionRead(code=p.value, label=p.label, app=p.value.split(".", 1)[0]) for p in catalog]

    async def list_roles(
        self, ctx: RequestContext, filters: RoleFilters, params: PageParams
    ) -> Page[RoleRead]:
        ctx.require(RbacPermission.READ)
        items, total = await self.repo.get_page(q=filters.q, limit=params.size, offset=params.offset)
        return Page[RoleRead].build(items, total, params)

    async def get_role(self, ctx: RequestContext, role_id: int) -> Role:
        ctx.require(RbacPermission.READ)
        return await self._get(role_id)

    async def permissions_for_user(self, user_id: int) -> frozenset[str]:
        return frozenset(await self.repo.codes_for_user(user_id))

    # --- Boshqa modullar uchun ---

    async def ensure_grantable(self, ctx: RequestContext, role_ids: Iterable[int]) -> list[Role]:
        """Rollar mavjud va aktyor ularni bera oladimi. `users` moduli rol biriktirishda chaqiradi."""
        ids = set(role_ids)
        roles = await self.repo.get_by_ids(ids)
        missing = ids - {role.id for role in roles}
        if missing:
            raise NotFoundException(f"Rol topilmadi: {sorted(missing)}", code="ROLE_NOT_FOUND")
        if not ctx.has_all(await self.repo.codes_for_roles(ids)):
            raise PermissionDeniedException(
                "O'zingizda yo'q ruxsatli rolni bera olmaysiz", code="PRIVILEGE_ESCALATION"
            )
        return roles

    # --- Yozish ---

    async def create_role(self, ctx: RequestContext, data: RoleCreate) -> Role:
        ctx.require(RbacPermission.MANAGE)
        self._ensure_grantable_codes(ctx, data.permissions)
        await self._ensure_name_free(data.name)

        async with in_transaction():
            role = await self.repo.create(data.model_dump(exclude={"permissions"}))
            await self.repo.set_permissions(role, sorted(data.permissions))
            await self.audit.record(
                ctx,
                AuditAction.CREATE,
                AUDIT_ENTITY,
                role.id,
                changes={"name": role.name, "permissions": sorted(data.permissions)},
            )
        return await self._get(role.id)

    async def update_role(self, ctx: RequestContext, role_id: int, data: RoleUpdate) -> Role:
        ctx.require(RbacPermission.MANAGE)
        role = await self._get(role_id)
        before = self._snapshot(role)
        # Kuchliroq rolni tahrirlash — uni o'ziga berib olish bilan teng
        self._ensure_grantable_codes(ctx, self._codes(role))

        changes = data.model_dump(exclude_unset=True, exclude={"permissions"})
        if "name" in changes:
            await self._ensure_name_free(changes["name"], exclude_id=role.id)

        async with in_transaction():
            if changes:
                role = await self.repo.update(role, changes)
            if data.permissions is not None:
                self._ensure_grantable_codes(ctx, data.permissions)
                await self.repo.set_permissions(role, sorted(data.permissions))
            role = await self._get(role.id)
            await self.audit.record(
                ctx, AuditAction.UPDATE, AUDIT_ENTITY, role.id, changes=diff(before, self._snapshot(role))
            )
        return role

    async def delete_role(self, ctx: RequestContext, role_id: int) -> None:
        ctx.require(RbacPermission.MANAGE)
        role = await self._get(role_id)
        if role.is_system:
            raise DomainException("Tizim rolini o'chirib bo'lmaydi", code="SYSTEM_ROLE")
        self._ensure_grantable_codes(ctx, self._codes(role))
        async with in_transaction():
            await self.repo.delete(role)
            await self.audit.record(
                ctx, AuditAction.DELETE, AUDIT_ENTITY, role_id, changes={"name": role.name}
            )

    # --- Ichki ---

    async def _get(self, role_id: int) -> Role:
        role = await self.repo.get_by_id(role_id)
        if role is None:
            raise NotFoundException(f"Rol topilmadi (ID {role_id})", code="ROLE_NOT_FOUND")
        return role

    async def _ensure_name_free(self, name: str, *, exclude_id: int | None = None) -> None:
        if await self.repo.name_exists(name, exclude_id=exclude_id):
            raise ConflictException("Bu nomdagi rol allaqachon mavjud", code="ROLE_NAME_TAKEN")

    @staticmethod
    def _ensure_grantable_codes(ctx: RequestContext, codes: set[str]) -> None:
        if unknown := catalog.unknown(codes):
            raise DomainException(f"Noma'lum ruxsat: {', '.join(sorted(unknown))}", code="UNKNOWN_PERMISSION")
        if not ctx.has_all(codes):
            raise PermissionDeniedException(
                "O'zingizda yo'q ruxsatni bera olmaysiz", code="PRIVILEGE_ESCALATION"
            )

    @staticmethod
    def _codes(role: Role) -> set[str]:
        """`role.permissions` oldindan yuklangan bo'lishi kerak (`_get`)."""
        return {p.code for p in role.permissions}

    @classmethod
    def _snapshot(cls, role: Role) -> dict[str, Any]:
        return {"name": role.name, "description": role.description, "permissions": sorted(cls._codes(role))}
