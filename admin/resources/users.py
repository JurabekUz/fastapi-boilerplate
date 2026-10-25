from uuid import UUID

from fastadmin import TortoiseModelAdmin, register

from core.context import RequestContext
from modules.users.dependencies import get_user_service
from modules.users.models import User


@register(User)
class UserAdmin(TortoiseModelAdmin):
    list_display = ("id", "full_name", "email", "is_active", "is_superuser", "created_at")
    list_display_links = ("id", "full_name")
    exclude = ("hashed_password",)
    readonly_fields = ("created_at", "updated_at")
    search_fields = ("full_name", "email")
    list_filter = ("is_active", "is_superuser")
    ordering = ("-created_at",)

    async def authenticate(self, username: str, password: str) -> UUID | int | None:
        user = await get_user_service().authenticate_admin(username, password)
        return user.id if user else None

    async def change_password(self, id: UUID | int | str, password: str) -> None:
        # Panelga faqat superuser kiradi — amal tizim nomidan bajariladi
        await get_user_service().set_password(RequestContext.system(), int(id), password)
