from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True, slots=True)
class Notification:
    title: str
    body: str
    # Kanalga xos qabul qiluvchi (chat_id, email, telefon). None — kanal standarti.
    recipient: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


class NotificationChannel(Protocol):
    name: str

    async def send(self, notification: Notification) -> bool:
        """Muvaffaqiyatli yuborilsa `True`. Hech qachon exception ko'tarmaydi."""
        ...
