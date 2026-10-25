"""ERROR loglarini Telegram'ga yuboruvchi handler.

`core.logging.setup_logging(extra_handlers=[...])` orqali ulanadi va
QueueListener thread'ida ishlaydi — shuning uchun sinxron HTTP so'rov
so'rovlarni bloklamaydi. Bir xil xatolik `cooldown` soniya ichida qayta yuborilmaydi.
"""

import logging
import time

import httpx

from shared.notifications.channels import TELEGRAM_API, format_telegram_html


class TelegramLogHandler(logging.Handler):
    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        app_name: str,
        *,
        cooldown: float = 60.0,
        timeout: float = 5.0,
    ) -> None:
        super().__init__(level=logging.ERROR)
        self._url = f"{TELEGRAM_API}/bot{bot_token}/sendMessage"
        self._chat_id = chat_id
        self._app_name = app_name
        self._cooldown = cooldown
        self._client = httpx.Client(timeout=timeout)
        self._last_sent: dict[str, float] = {}

    def _is_duplicate(self, record: logging.LogRecord) -> bool:
        key = f"{record.name}:{record.lineno}:{record.getMessage()[:200]}"
        now = time.monotonic()
        if now - self._last_sent.get(key, 0.0) < self._cooldown:
            return True
        self._last_sent = {k: t for k, t in self._last_sent.items() if now - t < self._cooldown}
        self._last_sent[key] = now
        return False

    def emit(self, record: logging.LogRecord) -> None:
        if self._is_duplicate(record):
            return
        try:
            text = format_telegram_html(f"🚨 {self._app_name}", self.format(record))
            self._client.post(self._url, json={"chat_id": self._chat_id, "text": text, "parse_mode": "HTML"})
        except Exception:
            self.handleError(record)

    def close(self) -> None:
        self._client.close()
        super().close()
