"""
src/main.py

Application entry point. This file:
  1. Configures fastadmin environment variables (must happen before importing fastadmin)
  2. Creates the FastAPI app with a Tortoise ORM async lifespan
  3. Registers global exception handlers
  4. Mounts all API routers with their URL prefixes
  5. Mounts the fastadmin GUI at /admin
  6. Provides basic health-check endpoints

Run with:
    poetry run uvicorn src.main:app --reload
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from tortoise.contrib.fastapi import RegisterTortoise

from src.config import config
from src.database import TORTOISE_ORM
from src.common.exceptions import DomainException, domain_exception_handler

# ---------------------------------------------------------------------------
# IMPORTANT: Set fastadmin env vars BEFORE importing fastadmin.
# fastadmin reads these once at import time — setting them after is too late.
# ---------------------------------------------------------------------------
os.environ["ADMIN_USER_MODEL"] = config.ADMIN_USER_MODEL
os.environ["ADMIN_USER_MODEL_USERNAME_FIELD"] = config.ADMIN_USER_MODEL_USERNAME_FIELD
os.environ["ADMIN_SECRET_KEY"] = config.SECRET_KEY

# Import fastadmin AFTER env vars are set
from fastadmin import fastapi_app as admin_app  # noqa: E402

# Admin resource registry — importing this triggers all @register() decorators
import src.admin.setup  # noqa: F401, E402

# Routers
from src.modules.user.router import auth_router, user_router  # noqa: E402
from src.admin.router import admin_router  # noqa: E402

# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Manages the database connection lifecycle.
    RegisterTortoise connects on startup and cleanly disconnects on shutdown.
    generate_schemas=True in DEBUG mode auto-creates tables without migrations.
    In production, always use aerich migrations instead.
    """
    async with RegisterTortoise(
        app=app,
        config=TORTOISE_ORM,
        # Auto-creates tables in DEBUG mode — disable in production, use aerich instead
        generate_schemas=config.DEBUG,
        add_exception_handlers=True,
    ):
        logger.info("Database connected.")
        yield
        logger.info("Database disconnected.")


# ---------------------------------------------------------------------------
# Application instance
# ---------------------------------------------------------------------------
app = FastAPI(
    title=config.APP_NAME,
    description="FastAPI boilerplate with Tortoise ORM, JWT auth, RBAC, and fastadmin.",
    version="1.0.0",
    lifespan=lifespan,
    debug=config.DEBUG,
)


# ---------------------------------------------------------------------------
# 1. Global exception handlers
# ---------------------------------------------------------------------------
app.add_exception_handler(DomainException, domain_exception_handler)


# ---------------------------------------------------------------------------
# 2. API Routers
# ---------------------------------------------------------------------------
app.include_router(auth_router, prefix="/api/auth")
app.include_router(user_router, prefix="/api/users")
app.include_router(admin_router, prefix="/api/admin")


# ---------------------------------------------------------------------------
# 3. Admin GUI panel
# ---------------------------------------------------------------------------
# Mounts the fastadmin SPA at /admin
app.mount("/admin", admin_app)


# ---------------------------------------------------------------------------
# 4. System endpoints
# ---------------------------------------------------------------------------
@app.get("/", tags=["System"])
async def root():
    """API welcome message and links to useful routes."""
    return {
        "message": f"Welcome to {config.APP_NAME}",
        "docs": "/docs",
        "admin_gui": "/admin",
        "health": "/health",
    }


@app.get("/health", tags=["System"])
async def health():
    """Simple liveness probe used by container orchestrators (Docker, k8s)."""
    return {"status": "healthy"}
