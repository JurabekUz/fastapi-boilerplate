"""Xatoliklar ierarxiyasi va global handlerlar.

Servislar faqat `AppException` vorislarini ko'taradi — hech qachon `HTTPException`.
HTTP status kodi va `code` klass atributi orqali belgilanadi, shuning uchun
yangi xatolik turi handler'ni o'zgartirishni talab qilmaydi:

    class InsufficientStockException(ConflictException):
        code = "INSUFFICIENT_STOCK"

Barcha xatolik javoblari bitta shaklda (`ErrorResponse`) qaytadi.
"""

import logging
from typing import Any, cast

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException
from tortoise.exceptions import DoesNotExist, IntegrityError

from core.request_meta import current_meta

logger = logging.getLogger(__name__)


class ErrorDetail(BaseModel):
    field: str | None = None
    message: str


class ErrorResponse(BaseModel):
    success: bool = False
    code: str
    message: str
    details: list[ErrorDetail] = []
    request_id: str | None = None


class AppException(Exception):
    status_code: int = status.HTTP_400_BAD_REQUEST
    code: str = "BAD_REQUEST"
    message: str = "So'rovni bajarib bo'lmadi"

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        details: list[ErrorDetail] | None = None,
    ) -> None:
        self.message = message or self.message
        self.code = code or self.code
        self.details = details or []
        super().__init__(self.message)


class DomainException(AppException):
    """Biznes qoidasi buzilganda (400)."""


class UnauthorizedException(AppException):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "UNAUTHORIZED"
    message = "Avtorizatsiyadan o'tilmagan"


class PermissionDeniedException(AppException):
    status_code = status.HTTP_403_FORBIDDEN
    code = "PERMISSION_DENIED"
    message = "Bu amalni bajarish uchun ruxsat yo'q"


class NotFoundException(AppException):
    status_code = status.HTTP_404_NOT_FOUND
    code = "NOT_FOUND"
    message = "Ma'lumot topilmadi"


class ConflictException(AppException):
    status_code = status.HTTP_409_CONFLICT
    code = "CONFLICT"
    message = "Ma'lumot allaqachon mavjud yoki holati ziddiyatli"


def _response(
    status_code: int,
    code: str,
    message: str,
    details: list[ErrorDetail] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    meta = current_meta()
    body = ErrorResponse(
        code=code,
        message=message,
        details=details or [],
        request_id=meta.request_id if meta else None,
    )
    return JSONResponse(status_code=status_code, content=body.model_dump(), headers=headers)


async def app_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    exc = cast(AppException, exc)
    headers = {"WWW-Authenticate": "Bearer"} if isinstance(exc, UnauthorizedException) else None
    return _response(exc.status_code, exc.code, exc.message, exc.details, headers)


async def validation_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    exc = cast(RequestValidationError, exc)
    details = [
        ErrorDetail(
            # ("body", "email") → "email"; query/path parametrlari uchun ham nom qoladi
            field=".".join(str(part) for part in err.get("loc", ())[1:]) or None,
            message=err.get("msg", ""),
        )
        for err in exc.errors()
    ]
    return _response(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "VALIDATION_ERROR",
        "Ma'lumotlarni tekshirishda xatolik",
        details,
    )


async def http_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    exc = cast(StarletteHTTPException, exc)
    return _response(
        exc.status_code,
        "HTTP_ERROR",
        exc.detail,
        headers=getattr(exc, "headers", None),
    )


async def not_found_handler(_: Request, __: Exception) -> JSONResponse:
    return _response(status.HTTP_404_NOT_FOUND, NotFoundException.code, NotFoundException.message)


async def integrity_error_handler(_: Request, exc: Exception) -> JSONResponse:
    # DB xabarini (jadval/ustun nomlari) mijozga chiqarmaymiz — faqat logga.
    logger.warning("IntegrityError: %s", exc)
    return _response(status.HTTP_409_CONFLICT, ConflictException.code, ConflictException.message)


async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Kutilmagan xatolik", exc_info=exc)
    return _response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "INTERNAL_ERROR",
        "Serverda kutilmagan xatolik yuz berdi",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(DoesNotExist, not_found_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)


ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    code: {"model": ErrorResponse} for code in (400, 401, 403, 404, 409, 422)
}
