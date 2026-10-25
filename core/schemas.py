"""Butun ilova bo'ylab ishlatiladigan umumiy javob sxemalari."""

from pydantic import BaseModel, ConfigDict


class ActionResponse(BaseModel):
    """Murakkab yozish amallari uchun yengil javob (frontend keshni yangilaydi)."""

    success: bool = True
    message: str = "Amaliyot muvaffaqiyatli bajarildi"
    id: int | None = None


class SelectOption(BaseModel):
    """Dropdown/select uchun minimal `id` + `name`."""

    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)
