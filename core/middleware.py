"""So'rov meta-ma'lumotlarini (`core.request_meta`) o'rnatuvchi sof ASGI middleware.

`BaseHTTPMiddleware` ishlatilmaydi: u contextvars va streaming javoblar bilan
muammoli. Bu middleware har bir so'rovga `X-Request-ID` beradi (mijoz yuborgan
bo'lsa — o'shani) va uni javob sarlavhasiga qaytaradi.
"""

import re
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from core.request_meta import RequestMeta, bind_meta

REQUEST_ID_HEADER = "X-Request-ID"
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


class RequestMetaMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        incoming = headers.get(REQUEST_ID_HEADER, "")
        request_id = incoming if _VALID_REQUEST_ID.match(incoming) else uuid4().hex
        client = scope.get("client")

        meta = RequestMeta(
            request_id=request_id,
            ip=client[0] if client else None,
            user_agent=headers.get("user-agent"),
        )

        async def send_with_request_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
            await send(message)

        with bind_meta(meta):
            await self.app(scope, receive, send_with_request_id)
