"""Testlar haqiqiy Postgres'da ishlaydi (sqlite emas — Decimal, lock, JSON xatti-harakati farq qiladi).

Baza sessiya boshida `TEST_DATABASE_URL` bo'yicha yaratiladi va oxirida o'chiriladi.
Har bir testdan keyin barcha jadvallar TRUNCATE qilinadi.
"""

import os
from collections.abc import AsyncIterator

# Settings import qilinishidan oldin — .env'dagi qiymatlardan ustun turadi
os.environ["ENVIRONMENT"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["TELEGRAM_LOG_ERRORS"] = "false"

import pytest
from httpx import ASGITransport, AsyncClient
from tortoise import Tortoise

from core.config import settings
from core.database import build_tortoise_config
from main import app


@pytest.fixture(scope="session", autouse=True)
async def database() -> AsyncIterator[None]:
    await Tortoise.init(config=build_tortoise_config(settings.TEST_DATABASE_URL), _create_db=True)
    await Tortoise.generate_schemas()
    yield
    await Tortoise._drop_databases()


@pytest.fixture(autouse=True)
async def clean_tables() -> AsyncIterator[None]:
    yield
    tables = [model._meta.db_table for models in Tortoise.apps.values() for model in models.values()]
    await Tortoise.get_connection("default").execute_script(
        f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE"
    )


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
