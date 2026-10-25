"""Logging sozlamasi: konsol + `storage/logs/app.log` + `storage/logs/error.log`.

Har bir yozuvga joriy `request_id` qo'shiladi. Sekin handlerlar (masalan,
Telegram) `extra_handlers` orqali beriladi va alohida thread'da ishlaydi —
so'rovlarni bloklamaydi.
"""

import logging
import queue
import sys
from logging.handlers import QueueHandler, QueueListener, RotatingFileHandler

from core.config import settings
from core.request_meta import current_meta

LOG_FORMAT = "%(asctime)s %(levelname)-8s [%(request_id)s] %(name)s: %(message)s"

_listener: QueueListener | None = None


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        meta = current_meta()
        record.request_id = meta.request_id if meta else "-"
        return True


def setup_logging(extra_handlers: list[logging.Handler] | None = None) -> None:
    global _listener
    shutdown_logging()

    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(LOG_FORMAT)
    request_id_filter = RequestIdFilter()

    console = logging.StreamHandler(sys.stdout)
    app_file = RotatingFileHandler(
        settings.LOG_DIR / "app.log",
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    error_file = RotatingFileHandler(
        settings.LOG_DIR / "error.log",
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    error_file.setLevel(logging.ERROR)

    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(settings.LOG_LEVEL.upper())
    for handler in (console, app_file, error_file):
        handler.addFilter(request_id_filter)
        handler.setFormatter(formatter)
        root.addHandler(handler)

    if extra_handlers:
        # request_id so'rov thread'ida yozilishi kerak, shuning uchun filter
        # QueueHandler'ga qo'yiladi; formatlashni esa har bir handler o'zi qiladi.
        log_queue: queue.Queue[logging.LogRecord] = queue.Queue(maxsize=1000)
        queue_handler = QueueHandler(log_queue)
        queue_handler.addFilter(request_id_filter)
        root.addHandler(queue_handler)
        _listener = QueueListener(log_queue, *extra_handlers, respect_handler_level=True)
        _listener.start()

    # uvicorn o'z handlerlarini o'rnatadi — ularni root orqali o'tkazamiz
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uv_logger = logging.getLogger(name)
        uv_logger.handlers.clear()
        uv_logger.propagate = True


def shutdown_logging() -> None:
    global _listener
    if _listener is not None:
        _listener.stop()
        _listener = None
