"""fastadmin GUI paneli (`/admin`).

fastadmin sozlamalarini import paytida `os.environ`dan o'qiydi, shuning uchun
`fastadmin` faqat `mount_admin()` ichida, env o'rnatilgandan keyin import qilinadi.
"""

import os

from fastapi import FastAPI

from core.config import settings


def mount_admin(app: FastAPI, path: str = "/admin") -> None:
    os.environ.update(
        {
            "ADMIN_PREFIX": path.strip("/"),
            "ADMIN_SITE_NAME": settings.ADMIN_SITE_NAME,
            "ADMIN_USER_MODEL": "User",
            "ADMIN_USER_MODEL_USERNAME_FIELD": "email",
            "ADMIN_SECRET_KEY": settings.SECRET_KEY.get_secret_value(),
            "ADMIN_SESSION_COOKIE_SECURE": str(settings.is_production).lower(),
        }
    )

    from fastadmin import fastapi_app as admin_app

    from admin.resources import audit, rbac, users  # noqa: F401 — @register dekoratorlarini ishga tushiradi

    app.mount(path, admin_app)
