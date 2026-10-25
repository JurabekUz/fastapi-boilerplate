from datetime import date
from typing import Any

from shared.audit.models import AuditLog
from shared.filters import apply_date_range, apply_ordering
from shared.pagination import paginate

ORDERING_FIELDS = ("created_at",)


class AuditLogRepository:
    async def create(self, data: dict[str, Any]) -> AuditLog:
        return await AuditLog.create(**data)

    async def get_page(
        self,
        *,
        entity: str | None,
        entity_id: str | None,
        actor_id: int | None,
        action: str | None,
        from_date: date | None,
        to_date: date | None,
        ordering: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[AuditLog], int]:
        query = AuditLog.all()
        exact = {"entity": entity, "entity_id": entity_id, "actor_id": actor_id, "action": action}
        query = query.filter(**{key: value for key, value in exact.items() if value is not None})
        query = apply_date_range(query, from_date, to_date)
        query = apply_ordering(query, ordering, ORDERING_FIELDS)
        return await paginate(query, limit, offset)
