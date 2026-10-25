"""Ruxsatlar katalogi — ruxsatlar kodda, rollar DB'da.

Kod aynan ruxsatni tekshiradi (`ctx.require(UserPermission.CREATE)`), shuning uchun
ruxsatlar ro'yxati kodda turadi va xato yozilgan nom pyrefly'da ushlanadi.
Rollar esa — ruxsatlar to'plami — admin tomonidan DB'da boshqariladi.

Har bir app `permissions.py`da o'z ruxsatlarini e'lon qiladi:

    class UserPermission(PermissionEnum):
        CREATE = "users.create", "Foydalanuvchi yaratish"

    PERMISSIONS = UserPermission

`main.py` ishga tushganda barcha app'lardagi `PERMISSIONS`ni katalogga yig'adi.
"""

from collections.abc import Iterator
from enum import StrEnum
from typing import Self


class PermissionEnum(StrEnum):
    """Qiymati — kod (`"<app>.<action>"`), `label` — UI uchun o'zbekcha nom."""

    label: str

    def __new__(cls, value: str, label: str) -> Self:
        member = str.__new__(cls, value)
        member._value_ = value
        member.label = label
        return member


class PermissionCatalog:
    def __init__(self) -> None:
        self._items: dict[str, PermissionEnum] = {}

    def register(self, app: str, permissions: type[PermissionEnum]) -> None:
        for permission in permissions:
            if not permission.value.startswith(f"{app}."):
                raise ValueError(f"'{permission.value}' ruxsati '{app}.' bilan boshlanishi kerak")
            existing = self._items.get(permission.value)
            if existing is not None and existing is not permission:
                raise ValueError(f"Ruxsat ikki marta e'lon qilingan: {permission.value}")
            self._items[permission.value] = permission

    def __contains__(self, code: object) -> bool:
        return code in self._items

    def __iter__(self) -> Iterator[PermissionEnum]:
        return iter(sorted(self._items.values()))

    def unknown(self, codes: set[str]) -> set[str]:
        return codes - self._items.keys()


catalog = PermissionCatalog()
