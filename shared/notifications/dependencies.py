from core.config import settings
from shared.notifications.base import NotificationChannel
from shared.notifications.channels import LogChannel, TelegramChannel
from shared.notifications.services import NotificationService


def get_notification_service() -> NotificationService:
    channels: list[NotificationChannel] = [LogChannel()]
    if settings.TELEGRAM_BOT_TOKEN:
        channels.append(
            TelegramChannel(settings.TELEGRAM_BOT_TOKEN.get_secret_value(), settings.TELEGRAM_CHAT_ID)
        )
    return NotificationService(channels)
