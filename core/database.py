"""Tortoise ORM konfiguratsiyasi.

Runtime (`main.py`), migratsiya CLI va testlar shu lug'atdan foydalanadi:
    uv run tortoise -c core.database.TORTOISE_ORM makemigrations
"""

from typing import Any

from core.config import settings
from core.registry import ALL_APPS, app_package


def build_tortoise_config(db_url: str) -> dict[str, Any]:
    return {
        "connections": {"default": db_url},
        "apps": {
            name: {
                "models": [f"{app_package(name)}.models"],
                "migrations": f"migrations.{name}",
                "default_connection": "default",
            }
            for name in ALL_APPS
        },
        "use_tz": True,
        "timezone": "UTC",
    }


TORTOISE_ORM = build_tortoise_config(settings.DATABASE_URL)
