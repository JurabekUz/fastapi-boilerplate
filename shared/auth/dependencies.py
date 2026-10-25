"""RequestContext yaratiladigan yagona joy.

    @router.post("/products", response_model=ProductRead, status_code=201)
    async def create_product(
        data: ProductCreate,
        ctx: Annotated[RequestContext, Depends(require(ProductPermission.CREATE))],
        service: ProductServiceDep,
    ):
        return await service.create(ctx, data)

Router'dagi `require()` — tez rad etish va OpenAPI uchun. Servis ichida ham
`ctx.require()` chaqiriladi, chunki servis router'siz (task, boshqa servis) ham ishlaydi.
"""

from collections.abc import Awaitable, Callable
from enum import StrEnum
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.context import RequestContext
from core.exceptions import UnauthorizedException
from core.security import TokenType, decode_token
from shared.auth.context_loader import load_context

bearer_scheme = HTTPBearer(auto_error=False)


async def get_ctx(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> RequestContext:
    if credentials is None:
        raise UnauthorizedException()

    payload = decode_token(credentials.credentials, TokenType.ACCESS)
    if payload is None or not str(payload["sub"]).isdigit():
        raise UnauthorizedException("Token yaroqsiz yoki muddati tugagan", code="INVALID_TOKEN")

    ctx = await load_context(int(payload["sub"]))
    if ctx is None:
        raise UnauthorizedException("Foydalanuvchi topilmadi yoki faol emas", code="INVALID_TOKEN")
    return ctx


CurrentContext = Annotated[RequestContext, Depends(get_ctx)]


def require(*permissions: StrEnum) -> Callable[[RequestContext], Awaitable[RequestContext]]:
    """`get_ctx` + ruxsat tekshiruvi. Barcha ruxsatlar talab qilinadi."""

    async def dependency(ctx: CurrentContext) -> RequestContext:
        ctx.require(*permissions)
        return ctx

    return dependency
