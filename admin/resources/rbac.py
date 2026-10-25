from fastadmin import TortoiseInlineModelAdmin, TortoiseModelAdmin, register

from shared.rbac.models import Role, RolePermission


class RolePermissionInline(TortoiseInlineModelAdmin):
    model = RolePermission
    fk_name = "role"
    list_display = ("code",)


@register(Role)
class RoleAdmin(TortoiseModelAdmin):
    """Ruxsatlarni API (`PATCH /roles/{id}`) orqali o'zgartirish tavsiya etiladi:
    u katalog va privilege escalation tekshiruvidan o'tadi."""

    list_display = ("id", "name", "is_system", "created_at")
    search_fields = ("name",)
    readonly_fields = ("created_at", "updated_at")
    inlines = (RolePermissionInline,)
