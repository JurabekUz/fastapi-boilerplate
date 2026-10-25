"""RequestContext'ni yuklash funksiyasi.

`shared` hech qachon `modules`dan import qilmaydi, foydalanuvchi esa `modules/users`da.
Shuning uchun loader `main.py`da ro'yxatdan o'tkaziladi:

    configure_context_loader(users_context_loader)
"""

from collections.abc import Awaitable, Callable

from core.context import RequestContext

type ContextLoader = Callable[[int], Awaitable[RequestContext | None]]

_loader: ContextLoader | None = None


def configure_context_loader(loader: ContextLoader) -> None:
    global _loader
    _loader = loader


async def load_context(user_id: int) -> RequestContext | None:
    if _loader is None:
        raise RuntimeError("ContextLoader sozlanmagan: main.py'da configure_context_loader() chaqiring")
    return await _loader(user_id)
