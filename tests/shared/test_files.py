from io import BytesIO
from pathlib import Path

import pytest
from fastapi import UploadFile
from starlette.datastructures import Headers

from core.exceptions import DomainException
from shared.files import FileStorageService


def _upload(content: bytes, filename: str, content_type: str) -> UploadFile:
    return UploadFile(BytesIO(content), filename=filename, headers=Headers({"content-type": content_type}))


async def test_save_uses_generated_name(tmp_path: Path) -> None:
    service = FileStorageService(media_dir=tmp_path)
    stored = await service.save(_upload(b"img", "../../etc/passwd.PNG", "image/png"), folder="avatars")

    assert stored.path.startswith("avatars/")
    assert stored.path.endswith(".png")
    assert ".." not in stored.path
    assert (tmp_path / stored.path).read_bytes() == b"img"


async def test_rejects_wrong_type_and_size(tmp_path: Path) -> None:
    service = FileStorageService(media_dir=tmp_path, max_size_mb=1)
    with pytest.raises(DomainException):
        await service.save(_upload(b"x", "a.exe", "application/x-msdownload"), folder="docs")
    with pytest.raises(DomainException) as exc:
        await service.save(_upload(b"x" * (2 * 1024 * 1024), "a.png", "image/png"), folder="docs")
    assert exc.value.code == "FILE_TOO_LARGE"
    assert not any(p.is_file() for p in tmp_path.rglob("*"))


async def test_delete_blocks_path_traversal(tmp_path: Path) -> None:
    with pytest.raises(DomainException):
        await FileStorageService(media_dir=tmp_path).delete("../outside.txt")
