import logging
from collections.abc import Sequence

from shared.notifications.base import Notification, NotificationChannel

logger = logging.getLogger(__name__)


class NotificationService:
    """Bildirishnomani bir yoki bir nechta kanal orqali yuboradi."""

    def __init__(self, channels: Sequence[NotificationChannel]) -> None:
        self._channels = {channel.name: channel for channel in channels}

    async def send(
        self, notification: Notification, *, channels: Sequence[str] | None = None
    ) -> dict[str, bool]:
        """Natija: `{"telegram": True, "log": True}`. Noma'lum kanal — `False`."""
        targets = channels or list(self._channels)
        results: dict[str, bool] = {}
        for name in targets:
            channel = self._channels.get(name)
            if channel is None:
                logger.warning("Noma'lum bildirishnoma kanali: %s", name)
                results[name] = False
                continue
            results[name] = await channel.send(notification)
        return results
