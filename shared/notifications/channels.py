import html
import logging

import httpx

from shared.notifications.base import Notification

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"
TELEGRAM_MAX_LENGTH = 4096


def format_telegram_html(title: str, body: str) -> str:
    header = f"<b>{html.escape(title)}</b>\n"
    room = TELEGRAM_MAX_LENGTH - len(header) - len("<pre></pre>") - len("\n…")
    text = body if len(body) <= room else body[:room] + "\n…"
    return f"{header}<pre>{html.escape(text)}</pre>"


class LogChannel:
    """Dev/test uchun — bildirishnomani faqat logga yozadi."""

    name = "log"

    async def send(self, notification: Notification) -> bool:
        logger.info("[notification] %s: %s", notification.title, notification.body)
        return True


class TelegramChannel:
    name = "telegram"

    def __init__(self, bot_token: str, default_chat_id: str | None, timeout: float = 5.0) -> None:
        self._url = f"{TELEGRAM_API}/bot{bot_token}/sendMessage"
        self._default_chat_id = default_chat_id
        self._timeout = timeout

    async def send(self, notification: Notification) -> bool:
        chat_id = notification.recipient or self._default_chat_id
        if not chat_id:
            logger.warning("Telegram: chat_id berilmagan, bildirishnoma yuborilmadi")
            return False
        payload = {
            "chat_id": chat_id,
            "text": format_telegram_html(notification.title, notification.body),
            "parse_mode": "HTML",
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(self._url, json=payload)
        except httpx.HTTPError as exc:
            logger.warning("Telegram'ga yuborib bo'lmadi: %s", exc)
            return False
        if response.is_error:
            logger.warning("Telegram xatosi %s: %s", response.status_code, response.text[:200])
            return False
        return True
