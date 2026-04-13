"""
src/modules/user/services.py

Business Logic Layer (BLL) for the User module.
All application rules live here — not in routers, not in repositories.

Responsibilities:
  - Validate business constraints (e.g. "email must be unique before creating")
  - Orchestrate calls to the repository layer
  - Raise DomainException for rule violations (caught by the global handler)
  - Hash passwords before persisting

The service is stateless — a new instance is created per request via Depends().
"""

from src.common.exceptions import DomainException, EntityNotFoundException
from src.common.security import create_access_token, hash_password, verify_password
from src.common.schemas import PageParams

from .repository import UserRepository
from .schemas import (
    Token,
    UserCreate,
    UserFilterParams,
    UserLogin,
    UserProfileUpdate,
    UserUpdate,
)


class UserService:
    def __init__(self, repo: UserRepository):
        # Repository injected at construction — easy to swap for testing
        self.repo = repo

    # -------------------------------------------------------------------------
    # Auth
    # -------------------------------------------------------------------------

    async def register(self, user_data: UserCreate) -> dict:
        """
        Registers a new user account.
        Steps:
          1. Check if the email is already taken (raises DomainException if so).
          2. Hash the plain-text password.
          3. Persist the record via repository and return the created user.
        """
        existing = await self.repo.get_by_email(user_data.email)
        if existing:
            raise DomainException("An account with this email already exists.")

        user_dict = user_data.model_dump()
        # Replace the plain password with its bcrypt hash before saving
        user_dict["hashed_password"] = hash_password(user_dict.pop("password"))

        return await self.repo.create(user_dict)

    async def login(self, login_data: UserLogin) -> Token:
        """
        Authenticates a user and returns a JWT access token.
        Steps:
          1. Look up the user by email.
          2. Verify the password hash matches.
          3. Check the account is not deactivated.
          4. Generate and return a JWT token.
        """
        user = await self.repo.get_by_email(login_data.email)

        # Intentionally use the same error for "not found" and "wrong password"
        # to prevent email enumeration attacks
        if not user or not verify_password(login_data.password, user.hashed_password):
            raise DomainException("Incorrect email or password.")

        if not user.is_active:
            raise DomainException("This account has been deactivated. Contact an administrator.")

        access_token = create_access_token(data={"sub": user.email})
        return Token(access_token=access_token)

    # -------------------------------------------------------------------------
    # Read
    # -------------------------------------------------------------------------

    async def get_by_id(self, user_id: int) -> dict:
        """
        Fetches a single user by ID.
        Raises EntityNotFoundException (→ 404) if the user does not exist.
        """
        user = await self.repo.get_by_id(user_id)
        if not user:
            raise EntityNotFoundException(f"User with id={user_id} was not found.")
        return user

    async def list_users(self, page_params: PageParams, filters: UserFilterParams) -> dict:
        """
        Returns a paginated list of users with optional filtering.
        Builds the PaginatedResponse-compatible dict for the router.
        """
        users, total = await self.repo.get_all(
            limit=page_params.size,
            offset=page_params.offset,
            q=filters.q,
            role=filters.role,
            is_active=filters.is_active,
        )
        pages = (total + page_params.size - 1) // page_params.size
        return {
            "items": users,
            "total": total,
            "page": page_params.page,
            "size": page_params.size,
            "pages": pages,
        }

    async def get_select(self, q: str | None = None) -> list:
        """
        Returns a minimal id+name list for frontend dropdowns.
        Only active users are included.
        """
        return await self.repo.get_select(q=q)

    # -------------------------------------------------------------------------
    # Write
    # -------------------------------------------------------------------------

    async def update_user(self, user_id: int, update_data: UserUpdate) -> dict:
        """
        Applies a partial update to a user (admin use).
        Only the fields explicitly set in update_data are updated.
        Raises EntityNotFoundException if user does not exist.
        Validates email uniqueness if email is being changed.
        """
        user = await self.get_by_id(user_id)
        data_dict = update_data.model_dump(exclude_unset=True)

        # Validate new email isn't in use by another user
        if "email" in data_dict and data_dict["email"] != user.email:
            if await self.repo.get_by_email(data_dict["email"]):
                raise DomainException("This email is already in use by another account.")

        return await self.repo.update(user_id, data_dict)

    async def update_profile(self, user_id: int, update_data: UserProfileUpdate) -> dict:
        """
        Self-service profile update (non-admin).
        Same as update_user but restricted to safe fields only.
        """
        data_dict = update_data.model_dump(exclude_unset=True)
        return await self.repo.update(user_id, data_dict)

    async def delete_user(self, user_id: int) -> bool:
        """
        Soft-deletes a user (sets is_active=False).
        Raises EntityNotFoundException if not found.
        """
        await self.get_by_id(user_id)  # Ensures 404 is raised if missing
        return await self.repo.delete(user_id)

    async def change_password(self, user_id: int, new_password: str) -> bool:
        """
        Hashes and saves a new password for the given user.
        Raises EntityNotFoundException if the user does not exist.
        """
        user = await self.get_by_id(user_id)
        user.hashed_password = hash_password(new_password)
        await user.save()
        return True
