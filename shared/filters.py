"""Repository'lar erkin kombinatsiya qiladigan query yordamchilari.

`BaseRepository` o'rniga kompozitsiya: har bir repository o'ziga kerakli
funksiyalarni tanlaydi. Bu yerda ORM modellari import qilinmaydi.
"""

from collections.abc import Collection
from datetime import UTC, date, datetime, time

from tortoise.expressions import Q
from tortoise.models import Model
from tortoise.queryset import QuerySet

from core.exceptions import DomainException


def alive[M: Model](query: QuerySet[M]) -> QuerySet[M]:
    """`SoftDeleteMixin` modellari uchun o'chirilmagan yozuvlar."""
    return query.filter(deleted_at__isnull=True)


def apply_search[M: Model](query: QuerySet[M], q: str | None, *fields: str) -> QuerySet[M]:
    """Bir nechta maydon bo'yicha `icontains`: `apply_search(qs, q, "name", "email")`."""
    if not q or not fields:
        return query
    condition = Q()
    for field in fields:
        condition |= Q(**{f"{field}__icontains": q.strip()})
    return query.filter(condition)


def apply_date_range[M: Model](
    query: QuerySet[M],
    from_date: date | None,
    to_date: date | None,
    field: str = "created_at",
) -> QuerySet[M]:
    """`to_date` kun oxirigacha kiradi: `to_date=2026-01-31` → `<= 2026-01-31 23:59:59.999999`."""
    if from_date:
        query = query.filter(**{f"{field}__gte": datetime.combine(from_date, time.min, tzinfo=UTC)})
    if to_date:
        query = query.filter(**{f"{field}__lte": datetime.combine(to_date, time.max, tzinfo=UTC)})
    return query


def apply_ordering[M: Model](
    query: QuerySet[M],
    ordering: str | None,
    allowed: Collection[str],
    default: str = "-created_at",
) -> QuerySet[M]:
    """`?ordering=-name` — faqat oq ro'yxatdagi maydonlar bo'yicha saralash."""
    if not ordering:
        return query.order_by(default)
    if ordering.lstrip("-") not in allowed:
        raise DomainException(
            f"Saralash maydoni noto'g'ri: {ordering}. Ruxsat etilganlar: {', '.join(sorted(allowed))}",
            code="INVALID_ORDERING",
        )
    return query.order_by(ordering)
