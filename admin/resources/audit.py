from uuid import UUID

from fastadmin import TortoiseModelAdmin, register

from shared.audit.models import AuditLog


@register(AuditLog)
class AuditLogAdmin(TortoiseModelAdmin):
    """Audit log faqat o'qish uchun."""

    list_display = ("id", "created_at", "action", "entity", "entity_id", "actor_id", "ip_address")
    list_filter = ("action", "entity")
    search_fields = ("entity", "entity_id", "request_id")
    ordering = ("-created_at",)

    async def has_add_permission(self, user_id: UUID | int | None = None) -> bool:
        return False

    async def has_change_permission(self, user_id: UUID | int | None = None) -> bool:
        return False

    async def has_delete_permission(self, user_id: UUID | int | None = None) -> bool:
        return False
