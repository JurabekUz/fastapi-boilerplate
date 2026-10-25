import pytest

from core.context import RequestContext
from core.exceptions import PermissionDeniedException, UnauthorizedException
from modules.users.permissions import UserPermission as P
from tests.factories import make_ctx


def test_has_and_require() -> None:
    ctx = make_ctx(P.READ)
    assert ctx.has(P.READ)
    assert not ctx.has(P.CREATE)
    ctx.require(P.READ)
    with pytest.raises(PermissionDeniedException, match=r"users\.create"):
        ctx.require(P.READ, P.CREATE)


@pytest.mark.parametrize("ctx", [RequestContext.system(), make_ctx(is_superuser=True)])
def test_privileged_contexts_pass_everything(ctx: RequestContext) -> None:
    assert ctx.has(P.CREATE)
    assert ctx.has_all({"anything.at_all"})


def test_has_all_is_subset_check() -> None:
    ctx = make_ctx(P.READ, P.CREATE)
    assert ctx.has_all({"users.read"})
    assert not ctx.has_all({"users.read", "users.update"})


def test_system_context_has_no_user() -> None:
    with pytest.raises(UnauthorizedException):
        RequestContext.system().require_user_id()


def test_context_is_immutable() -> None:
    ctx = make_ctx()
    with pytest.raises(AttributeError):
        ctx.user_id = 2  # type: ignore[misc]
