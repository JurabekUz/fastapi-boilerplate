"""Yuklangan fayllarni `storage/media/` ichiga xavfsiz saqlash.

Fayl nomi mijozdan olinmaydi (path traversal xavfi) — uuid bilan yaratiladi.
DB'da `StoredFile.path` (media'ga nisbatan yo'l) saqlanadi, URL emas.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Protocol
from uuid import uuid4

import anyio

from core.config import settings
from core.exceptions import DomainException

CHUNK_SIZE = 1024 * 1024

IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
DOCUMENT_TYPES = frozenset({"application/pdf"})


class Upload(Protocol):
    """`fastapi.UploadFile` shu shartnomaga mos — servis HTTP qatlamiga bog'lanmaydi."""

    filename: str | None
    content_type: str | None

    async def read(self, size: int = -1) -> bytes: ...


@dataclass(frozen=True, slots=True)
class StoredFile:
    path: str
    url: str
    size: int
    content_type: str


def media_url(path: str) -> str:
    return f"{settings.MEDIA_URL.rstrip('/')}/{path}"


class FileStorageService:
    def __init__(self, media_dir: Path | None = None, max_size_mb: int | None = None) -> None:
        self.media_dir = media_dir or settings.MEDIA_DIR
        self.max_size = (max_size_mb or settings.MAX_UPLOAD_SIZE_MB) * 1024 * 1024

    async def save(
        self, file: Upload, *, folder: str, allowed_types: frozenset[str] = IMAGE_TYPES
    ) -> StoredFile:
        content_type = file.content_type or ""
        if content_type not in allowed_types:
            raise DomainException(
                f"Fayl turi qo'llab-quvvatlanmaydi: {content_type or "noma'lum"}",
                code="UNSUPPORTED_FILE_TYPE",
            )

        suffix = PurePosixPath(file.filename or "").suffix.lower()[:10]
        relative = PurePosixPath(
            folder.strip("/"), datetime.now(UTC).strftime("%Y/%m"), f"{uuid4().hex}{suffix}"
        )
        target = self.media_dir / relative
        await anyio.Path(target.parent).mkdir(parents=True, exist_ok=True)

        size = 0
        try:
            async with await anyio.open_file(target, "wb") as out:
                while chunk := await file.read(CHUNK_SIZE):
                    size += len(chunk)
                    if size > self.max_size:
                        raise DomainException(
                            f"Fayl hajmi {self.max_size // (1024 * 1024)} MB dan oshmasligi kerak",
                            code="FILE_TOO_LARGE",
                        )
                    await out.write(chunk)
        except BaseException:
            await anyio.Path(target).unlink(missing_ok=True)
            raise

        path = relative.as_posix()
        return StoredFile(path=path, url=media_url(path), size=size, content_type=content_type)

    async def delete(self, path: str) -> None:
        target = (self.media_dir / path).resolve()
        if not target.is_relative_to(self.media_dir.resolve()):
            raise DomainException("Noto'g'ri fayl yo'li", code="INVALID_FILE_PATH")
        await anyio.Path(target).unlink(missing_ok=True)
