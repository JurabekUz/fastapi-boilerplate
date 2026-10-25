"""Ilovaning kirish nuqtasi (composition root).

Faqat shu yerda barcha qatlamlar bir-biriga ulanadi:
    uv run uvicorn main:app --reload
"""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from importlib import import_module
from types import ModuleType

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from tortoise import Tortoise
from tortoise.contrib.fastapi import RegisterTortoise

from admin import mount_admin
from core.config import settings
from core.context import RequestContext
from core.database import TORTOISE_ORM
from core.exceptions import ERROR_RESPONSES, register_exception_handlers
from core.logging import setup_logging, shutdown_logging
from core.middleware import RequestMetaMiddleware
from core.registry import ALL_APPS, app_package
from modules.users.dependencies import get_user_service
from shared.auth.context_loader import configure_context_loader
from shared.notifications.logging_handler import TelegramLogHandler
from shared.rbac.catalog import catalog

logger = logging.getLogger(__name__)


def _configure_logging() -> None:
    extra: list[logging.Handler] = []
    if settings.TELEGRAM_LOG_ERRORS and settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID:
        extra.append(
            TelegramLogHandler(
                settings.TELEGRAM_BOT_TOKEN.get_secret_value(),
                settings.TELEGRAM_CHAT_ID,
                app_name=f"{settings.APP_NAME} [{settings.ENVIRONMENT}]",
            )
        )
    setup_logging(extra_handlers=extra)


async def _load_context(user_id: int) -> RequestContext | None:
    return await get_user_service().build_context(user_id)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    _configure_logging()
    async with RegisterTortoise(app=app, config=TORTOISE_ORM, generate_schemas=False):
        logger.info("%s ishga tushdi (%s)", settings.APP_NAME, settings.ENVIRONMENT)
        yield
    shutdown_logging()


def _import_optional(name: str, submodule: str) -> ModuleType | None:
    path = f"{app_package(name)}.{submodule}"
    try:
        return import_module(path)
    except ModuleNotFoundError as exc:
        if exc.name != path:
            raise
        return None


def _register_apps() -> APIRouter:
    """`core.registry`dagi har bir app'ning `PERMISSIONS` va `router`ini ulaydi (bo'lsa)."""
    api = APIRouter(prefix=settings.API_PREFIX, responses=ERROR_RESPONSES)
    for name in ALL_APPS:
        if permissions := _import_optional(name, "permissions"):
            catalog.register(name, permissions.PERMISSIONS)
        if router := _import_optional(name, "router"):
            api.include_router(router.router)
    return api


def create_app() -> FastAPI:
    configure_context_loader(_load_context)

    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials="*" not in settings.CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestMetaMiddleware)
    register_exception_handlers(app)

    app.include_router(_register_apps())

    @app.get("/health", tags=["System"])
    async def health() -> dict[str, str]:
        """Liveness: jarayon ishlayaptimi."""
        return {"status": "ok"}

    @app.get("/ready", tags=["System"])
    async def ready() -> dict[str, str]:
        """Readiness: DB ulanishi ishlayaptimi."""
        await Tortoise.get_connection("default").execute_query("SELECT 1")
        return {"status": "ok"}

    # Production'da media'ni nginx beradi
    if not settings.is_production:
        settings.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
        app.mount(settings.MEDIA_URL, StaticFiles(directory=settings.MEDIA_DIR), name="media")

    mount_admin(app)
    return app


app = create_app()
