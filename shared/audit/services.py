"""Audit log: kim, qachon, nimani, qanday o'zgartirdi.

    await self.audit.record(ctx, AuditAction.UPDATE, "user", user.id, changes=diff(before, after))

Aktyor `ctx`dan olinadi (aniq argument), request_id/IP/User-Agent esa
`current_meta()`dan — servislar ularni uzatmaydi. Chaqiruvchi tranzaksiya ichida
bo'lsa, audit yozuvi ham o'sha tranzaksiyaga kiradi.
"""

from typing import Any

from core.context import RequestContext
from core.request_meta import current_meta
from shared.audit.enums import ActorType, AuditAction
from shared.audit.permissions import AuditPermission
from shared.audit.repository import AuditLogRepository
from shared.audit.schemas import AuditLogFilters, AuditLogRead
from shared.pagination import Page, PageParams

SENSITIVE_KEYS = frozenset(
    {"password", "hashed_password", "token", "access_token", "refresh_token", "secret"}
)
MASK = "***"
USER_AGENT_MAX = 512


def _mask(data: dict[str, Any]) -> dict[str, Any]:
    return {key: MASK if key in SENSITIVE_KEYS else value for key, value in data.items()}


def diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Faqat o'zgargan maydonlar: `{"email": {"old": "a@x", "new": "b@x"}}`. Maxfiy qiymatlar yashiriladi."""
    changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
    return {
        key: {"old": MASK, "new": MASK}
        if key in SENSITIVE_KEYS
        else {"old": before.get(key), "new": after.get(key)}
        for key in sorted(changed)
    }


def _actor_type(ctx: RequestContext | None) -> ActorType:
    match ctx:
        case RequestContext(is_system=True):
            return ActorType.SYSTEM
        case RequestContext(user_id=int()):
            return ActorType.USER
        case _:
            return ActorType.ANONYMOUS


class AuditService:
    def __init__(self, repo: AuditLogRepository) -> None:
        self.repo = repo

    async def record(
        self,
        ctx: RequestContext | None,
        action: AuditAction,
        entity: str,
        entity_id: int | str | None = None,
        *,
        changes: dict[str, Any] | None = None,
    ) -> None:
        """`ctx=None` — anonim aktyor (masalan, muvaffaqiyatsiz login)."""
        meta = current_meta()
        await self.repo.create(
            {
                "action": action,
                "entity": entity,
                "entity_id": str(entity_id) if entity_id is not None else None,
                "actor_type": _actor_type(ctx),
                "actor_id": ctx.user_id if ctx else None,
                "changes": _mask(changes) if changes else None,
                "request_id": meta.request_id if meta else None,
                "ip_address": meta.ip if meta else None,
                "user_agent": meta.user_agent[:USER_AGENT_MAX] if meta and meta.user_agent else None,
            }
        )

    async def list_logs(
        self, ctx: RequestContext, filters: AuditLogFilters, params: PageParams
    ) -> Page[AuditLogRead]:
        ctx.require(AuditPermission.READ)
        items, total = await self.repo.get_page(
            **filters.model_dump(), limit=params.size, offset=params.offset
        )
        return Page[AuditLogRead].build(items, total, params)
