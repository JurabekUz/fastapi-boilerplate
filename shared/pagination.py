"""Raqamli (page/size) pagination."""

from collections.abc import Sequence
from math import ceil
from typing import Annotated, Self

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field
from tortoise.models import Model
from tortoise.queryset import QuerySet


class PageParams(BaseModel):
    page: int = Field(1, ge=1)
    size: int = Field(20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


def page_params(
    page: Annotated[int, Query(ge=1, description="Sahifa raqami (1 dan)")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Sahifadagi elementlar soni")] = 20,
) -> PageParams:
    return PageParams(page=page, size=size)


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    size: int
    pages: int

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def build(cls, items: Sequence[object], total: int, params: PageParams) -> Self:
        """ORM obyektlari `T` sxemasiga aylantiriladi: `Page[UserRead].build(users, total, params)`."""
        return cls.model_validate(
            {
                "items": items,
                "total": total,
                "page": params.page,
                "size": params.size,
                "pages": ceil(total / params.size) if total else 0,
            },
            from_attributes=True,
        )


async def paginate[M: Model](query: QuerySet[M], limit: int, offset: int) -> tuple[list[M], int]:
    """Repository'lar uchun: `(sahifadagi elementlar, umumiy son)`."""
    total = await query.count()
    items = await query.limit(limit).offset(offset)
    return list(items), total
