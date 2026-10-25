"""Modellar uchun abstrakt mixinlar. Mantiq emas — faqat maydonlar."""

from tortoise import fields
from tortoise.models import Model


class TimestampMixin(Model):
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteMixin(Model):
    """`deleted_at IS NULL` — tirik yozuv. Repository'lar `filters.alive()` bilan filtrlaydi."""

    deleted_at = fields.DatetimeField(null=True, default=None, db_index=True)

    class Meta:
        abstract = True
