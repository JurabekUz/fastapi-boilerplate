from collections.abc import Iterable
from typing import Any

from tortoise.transactions import in_transaction

from core.context import RequestContext
from core.exceptions import (
    ConflictException,
    DomainException,
    NotFoundException,
    PermissionDeniedException,
    UnauthorizedException,
)
from core.schemas import SelectOption
from core.security import TokenType, create_token, decode_token, hash_password, verify_password
from modules.users.models import User
from modules.users.permissions import UserPermission
from modules.users.repository import UserRepository
from modules.users.schemas import (
    LoginRequest,
    MeRead,
    PasswordChange,
    ProfileUpdate,
    RegisterRequest,
    TokenPair,
    UserCreate,
    UserFilters,
    UserRead,
    UserUpdate,
)
from shared.audit import AuditAction, AuditService, diff
from shared.pagination import Page, PageParams
from shared.rbac.services import RoleService

AUDIT_ENTITY = "user"


def _snapshot(user: User) -> dict[str, Any]:
    """Audit diff uchun. `roles` oldindan yuklangan bo'lishi kerak (`get_detail`)."""
    return {
        "full_name": user.full_name,
        "email": user.email,
        "is_active": user.is_active,
        "role_ids": sorted(role.id for role in user.roles),
    }


class UserService:
    def __init__(self, repo: UserRepository, roles: RoleService, audit: AuditService) -> None:
        self.repo = repo
        self.roles = roles
        self.audit = audit

    # --- RequestContext ---

    async def build_context(self, user_id: int) -> RequestContext | None:
        """`shared.auth` uchun ContextLoader: har so'rovda bir marta chaqiriladi."""
        user = await self.repo.get_by_id(user_id)
        if user is None or not user.is_active:
            return None
        if user.is_superuser:
            return RequestContext(user_id=user.id, is_superuser=True)
        return RequestContext(user_id=user.id, permissions=await self.roles.permissions_for_user(user.id))

    # --- O'qish ---

    async def get_me(self, ctx: RequestContext) -> MeRead:
        user = await self._get_detail(ctx.require_user_id())
        return MeRead.model_validate(
            {**UserRead.model_validate(user).model_dump(), "permissions": sorted(ctx.permissions)}
        )

    async def get_user(self, ctx: RequestContext, user_id: int) -> User:
        ctx.require(UserPermission.READ)
        return await self._get_detail(user_id)

    async def list_users(
        self, ctx: RequestContext, filters: UserFilters, params: PageParams
    ) -> Page[UserRead]:
        ctx.require(UserPermission.READ)
        items, total = await self.repo.get_page(
            **filters.model_dump(), limit=params.size, offset=params.offset
        )
        return Page[UserRead].build(items, total, params)

    async def list_options(self, ctx: RequestContext, q: str | None) -> list[SelectOption]:
        ctx.require(UserPermission.READ)
        return [SelectOption(id=user.id, name=user.full_name) for user in await self.repo.list_options(q)]

    # --- Auth ---

    async def register(self, data: RegisterRequest) -> User:
        await self._ensure_email_free(data.email)
        async with in_transaction():
            user = await self.repo.create(
                {
                    "full_name": data.full_name,
                    "email": data.email,
                    "hashed_password": hash_password(data.password),
                }
            )
            await self.audit.record(
                RequestContext.for_user(user.id),
                AuditAction.CREATE,
                AUDIT_ENTITY,
                user.id,
                changes={"full_name": user.full_name, "email": user.email},
            )
        return await self._get_detail(user.id)

    async def authenticate(self, email: str, password: str) -> User | None:
        user = await self.repo.get_by_email(email.lower())
        if user is None or not verify_password(password, user.hashed_password):
            return None
        return user

    async def login(self, data: LoginRequest) -> TokenPair:
        user = await self.authenticate(data.email, data.password)
        # "topilmadi" va "parol xato" uchun bir xil javob — email'larni aniqlashga yo'l qo'ymaymiz
        if user is None:
            await self.audit.record(
                None, AuditAction.LOGIN_FAILED, AUDIT_ENTITY, changes={"email": data.email}
            )
            raise UnauthorizedException("Email yoki parol noto'g'ri", code="INVALID_CREDENTIALS")
        if not user.is_active:
            raise PermissionDeniedException(
                "Hisob faol emas. Administratorga murojaat qiling", code="USER_INACTIVE"
            )
        await self.audit.record(RequestContext.for_user(user.id), AuditAction.LOGIN, AUDIT_ENTITY, user.id)
        return self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> TokenPair:
        payload = decode_token(refresh_token, TokenType.REFRESH)
        if payload is None or not str(payload["sub"]).isdigit():
            raise UnauthorizedException("Refresh token yaroqsiz yoki muddati tugagan", code="INVALID_TOKEN")
        user = await self.repo.get_by_id(int(payload["sub"]))
        if user is None or not user.is_active:
            raise UnauthorizedException("Foydalanuvchi topilmadi yoki faol emas", code="INVALID_TOKEN")
        return self._issue_tokens(user)

    async def authenticate_admin(self, email: str, password: str) -> User | None:
        """fastadmin paneliga faqat faol superuser kira oladi."""
        user = await self.authenticate(email, password)
        if user is None or not user.is_active or not user.is_superuser:
            return None
        return user

    # --- Profil (o'zi) ---

    async def update_profile(self, ctx: RequestContext, data: ProfileUpdate) -> User:
        user = await self._get_detail(ctx.require_user_id())
        return await self._apply_update(ctx, user, data.model_dump(exclude_unset=True, exclude_none=True))

    async def change_password(self, ctx: RequestContext, data: PasswordChange) -> None:
        user = await self._get_detail(ctx.require_user_id())
        if not verify_password(data.current_password, user.hashed_password):
            raise DomainException("Joriy parol noto'g'ri", code="INVALID_PASSWORD")
        await self._set_password(ctx, user, data.new_password)

    # --- Boshqaruv ---

    async def create_user(self, ctx: RequestContext, data: UserCreate) -> User:
        ctx.require(UserPermission.CREATE)
        if data.role_ids:
            ctx.require(UserPermission.ASSIGN_ROLES)
        roles = await self.roles.ensure_grantable(ctx, data.role_ids) if data.role_ids else []
        await self._ensure_email_free(data.email)

        async with in_transaction():
            user = await self.repo.create(
                {
                    "full_name": data.full_name,
                    "email": data.email,
                    "hashed_password": hash_password(data.password),
                }
            )
            await self.repo.set_roles(user, roles)
            user = await self._get_detail(user.id)
            await self.audit.record(ctx, AuditAction.CREATE, AUDIT_ENTITY, user.id, changes=_snapshot(user))
        return user

    async def update_user(self, ctx: RequestContext, user_id: int, data: UserUpdate) -> User:
        ctx.require(UserPermission.UPDATE)
        user = await self._get_manageable(ctx, user_id)
        changes = data.model_dump(exclude_unset=True, exclude_none=True)
        if user.id == ctx.user_id and changes.get("is_active") is False:
            raise DomainException("O'zingizni faolsizlantira olmaysiz", code="SELF_MODIFICATION")
        return await self._apply_update(ctx, user, changes)

    async def deactivate_user(self, ctx: RequestContext, user_id: int) -> None:
        ctx.require(UserPermission.DEACTIVATE)
        user = await self._get_manageable(ctx, user_id)
        if user.id == ctx.user_id:
            raise DomainException("O'zingizni faolsizlantira olmaysiz", code="SELF_MODIFICATION")
        await self._apply_update(ctx, user, {"is_active": False}, action=AuditAction.DELETE)

    async def assign_roles(self, ctx: RequestContext, user_id: int, role_ids: Iterable[int]) -> User:
        ctx.require(UserPermission.ASSIGN_ROLES)
        user = await self._get_manageable(ctx, user_id)
        if user.id == ctx.user_id:
            raise DomainException("O'z rollaringizni o'zgartira olmaysiz", code="SELF_MODIFICATION")
        roles = await self.roles.ensure_grantable(ctx, role_ids)

        before = _snapshot(user)
        async with in_transaction():
            await self.repo.set_roles(user, roles)
            user = await self._get_detail(user.id)
            await self.audit.record(
                ctx, AuditAction.UPDATE, AUDIT_ENTITY, user.id, changes=diff(before, _snapshot(user))
            )
        return user

    async def set_password(self, ctx: RequestContext, user_id: int, new_password: str) -> None:
        ctx.require(UserPermission.SET_PASSWORD)
        user = await self._get_manageable(ctx, user_id)
        await self._set_password(ctx, user, new_password)

    # --- Ichki ---

    async def _get_detail(self, user_id: int) -> User:
        user = await self.repo.get_detail(user_id)
        if user is None:
            raise NotFoundException(f"Foydalanuvchi topilmadi (ID {user_id})", code="USER_NOT_FOUND")
        return user

    async def _get_manageable(self, ctx: RequestContext, user_id: int) -> User:
        """Kuchliroq foydalanuvchini boshqarish — uning huquqlarini egallash bilan teng."""
        user = await self._get_detail(user_id)
        if user.id == ctx.user_id:
            return user
        if user.is_superuser and not ctx.is_privileged:
            raise PermissionDeniedException(
                "Superuser'ni boshqarishga ruxsat yo'q", code="PRIVILEGE_ESCALATION"
            )
        if not ctx.has_all(await self.roles.permissions_for_user(user.id)):
            raise PermissionDeniedException(
                "Sizdan ko'proq ruxsatga ega foydalanuvchini boshqara olmaysiz", code="PRIVILEGE_ESCALATION"
            )
        return user

    def _issue_tokens(self, user: User) -> TokenPair:
        return TokenPair(
            access_token=create_token(user.id, TokenType.ACCESS),
            refresh_token=create_token(user.id, TokenType.REFRESH),
        )

    async def _ensure_email_free(self, email: str, *, exclude_id: int | None = None) -> None:
        if await self.repo.email_exists(email, exclude_id=exclude_id):
            raise ConflictException("Bu email bilan hisob allaqachon mavjud", code="EMAIL_TAKEN")

    async def _apply_update(
        self,
        ctx: RequestContext,
        user: User,
        changes: dict[str, Any],
        *,
        action: AuditAction = AuditAction.UPDATE,
    ) -> User:
        before = _snapshot(user)
        changes = {key: value for key, value in changes.items() if before.get(key) != value}
        if not changes:
            return user
        if "email" in changes:
            await self._ensure_email_free(changes["email"], exclude_id=user.id)
        async with in_transaction():
            user = await self.repo.update(user, changes)
            await self.audit.record(ctx, action, AUDIT_ENTITY, user.id, changes=diff(before, _snapshot(user)))
        return user

    async def _set_password(self, ctx: RequestContext, user: User, new_password: str) -> None:
        async with in_transaction():
            await self.repo.update(user, {"hashed_password": hash_password(new_password)})
            await self.audit.record(ctx, AuditAction.PASSWORD_CHANGE, AUDIT_ENTITY, user.id)
