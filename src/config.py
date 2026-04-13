"""
src/config.py

Centralized configuration management using pydantic-settings.
All environment variables are defined here and loaded from a .env file.
Never hard-code secrets — always use environment variables in production.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    # -------------------------------------------------------------------------
    # General app settings
    # -------------------------------------------------------------------------
    APP_NAME: str = "FastAPI Boilerplate"
    DEBUG: bool = False

    # -------------------------------------------------------------------------
    # Security — change this to a long random string in production!
    # Generate one with: python -c "import secrets; print(secrets.token_hex(32))"
    # -------------------------------------------------------------------------
    SECRET_KEY: str = "change-me-in-production"

    # -------------------------------------------------------------------------
    # FastAdmin GUI panel configuration
    # Tells fastadmin which model represents an admin user and which field is the login username
    # -------------------------------------------------------------------------
    ADMIN_USER_MODEL: str = "User"
    ADMIN_USER_MODEL_USERNAME_FIELD: str = "email"

    # -------------------------------------------------------------------------
    # PostgreSQL connection parameters
    # These map directly to environment variables in your .env file
    # -------------------------------------------------------------------------
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    DB_NAME: str = "boilerplate_db"

    # pydantic-settings will automatically read these from the .env file
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def DATABASE_URL(self) -> str:
        """
        Constructs a Tortoise-ORM compatible asyncpg connection string.
        Format: postgres://<user>:<password>@<host>:<port>/<dbname>
        """
        return f"postgres://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"


# Global singleton — import this across the entire project
config = Config()
