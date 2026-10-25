"""So'rov meta-ma'lumotlari — log va audit uchun, biznes qarorga ta'sir qilmaydi.

`RequestContextMiddleware` har bir HTTP so'rovda yozadi. O'qiydiganlar faqat
infratuzilma: logging, `shared.audit`, xatolik javoblari.
**Servis va repository `current_meta()`ni o'qimaydi.**

Background task'da meta yo'q (`None`) — kerak bo'lsa task o'zinikini o'rnatadi:

    with bind_meta(RequestMeta.new()):
        await do_work()
"""

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Self
from uuid import uuid4


@dataclass(frozen=True, slots=True)
class RequestMeta:
    request_id: str
    ip: str | None = None
    user_agent: str | None = None

    @classmethod
    def new(cls) -> Self:
        return cls(request_id=uuid4().hex)


_meta: ContextVar[RequestMeta | None] = ContextVar("request_meta", default=None)


def current_meta() -> RequestMeta | None:
    return _meta.get()


@contextmanager
def bind_meta(meta: RequestMeta) -> Generator[RequestMeta]:
    token = _meta.set(meta)
    try:
        yield meta
    finally:
        _meta.reset(token)
