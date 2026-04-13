"""
src/database.py

Tortoise ORM configuration dictionary.
This is the single source of truth for ORM connection settings.
It is consumed by:
  - RegisterTortoise() in main.py (runtime)
  - aerich CLI in pyproject.toml (migrations)

To add a new module's models, append its path to the "models" list below.
"""

from src.config import config

TORTOISE_ORM = {
    "connections": {
        # "default" is the connection name used by all models unless overridden
        "default": config.DATABASE_URL,
    },
    "apps": {
        # "models" is the Tortoise app name — referenced in ForeignKeyField strings like "models.User"
        "models": {
            "models": [
                # ---------------------------------------------------------------
                # Register ALL your domain model files here.
                # When you create a new module, add its path to this list.
                # ---------------------------------------------------------------
                "src.modules.user.models",
                # "src.modules.product.models",   ← example for future modules
            ],
            # Aerich migrations will be stored in src/migrations/
            "default_connection": "default",
        },
    },
}
