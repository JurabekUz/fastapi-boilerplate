"""RequestContext — "kim va nima qila oladi". Django'dagi `request.user` o'rnida.

So'rov boshida bir marta hisoblanadi (`shared.auth.get_ctx`) va servislarga **aniq
argument** sifatida uzatiladi — hech qachon contextvars orqali emas. Shunda servis
qaysi foydalanuvchi nomidan ishlayotgani signaturadan ko'rinib turadi, va u
router'dan ham, background task / skript / testdan ham bir xil chaqiriladi.

Faqat avtorizatsiya qaroriga ta'sir qiladigan maydonlar shu yerda.
request_id, ip, user_agent — `core.request_meta`da.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from core.exceptions import PermissionDeniedException, UnauthorizedException


@dataclass(frozen=True, slots=True)
class RequestContext:
    # None — tizim (background task, skript) yoki anonim aktyor
    user_id: int | None
    permissions: frozenset[str] = frozenset()
    is_superuser: bool = False
    is_system: bool = False

    @classmethod
    def system(cls) -> Self:
        """Background task, skript, event handler uchun — barcha ruxsatlar bor. Audit'da actor = system."""
        return cls(user_id=None, is_system=True)

    @classmethod
    def for_user(cls, user_id: int) -> Self:
        """Ruxsatsiz, faqat aktyorni bildiruvchi kontekst (masalan, login paytidagi audit uchun)."""
        return cls(user_id=user_id)

    @property
    def is_privileged(self) -> bool:
        return self.is_superuser or self.is_system

    def has(self, permission: StrEnum) -> bool:
        return self.is_privileged or permission.value in self.permissions

    def has_all(self, permissions: frozenset[str] | set[str]) -> bool:
        """`permissions` to'plamining hammasi bormi — privilege escalation tekshiruvi uchun."""
        return self.is_privileged or permissions <= self.permissions

    def require(self, *permissions: StrEnum) -> None:
        missing = [p.value for p in permissions if not self.has(p)]
        if missing:
            raise PermissionDeniedException(
                f"Ruxsat yetarli emas: {', '.join(missing)}", code="PERMISSION_DENIED"
            )

    def require_user_id(self) -> int:
        """Haqiqiy foydalanuvchi talab qilinadigan amallar uchun (`/me`)."""
        if self.user_id is None:
            raise UnauthorizedException()
        return self.user_id
