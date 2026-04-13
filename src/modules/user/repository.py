"""
src/modules/user/repository.py

Data Access Layer (DAL) for the User module.
This class is the ONLY place in the codebase that directly talks to the database
for user-related queries. No business logic lives here — just pure DB operations.

Pattern:
  - Service layer calls repository methods.
  - Repository methods execute Tortoise ORM queries and return model instances.

To add a new query:
  1. Add an async method here.
  2. Call it from UserService, never directly from a router.
"""

from typing import List, Optional, Tuple

from tortoise.expressions import Q

from .models import User


class UserRepository:
    """
    Encapsulates all database queries related to the User model.
    Pass an instance of this class into UserService via dependency injection.
    """

    async def create(self, data: dict) -> User:
        """
        Creates and persists a new User record.
        Expects a dict matching the User model's field names (password already hashed).
        """
        return await User.create(**data)

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Fetches a user by their unique email address.
        Returns None (not an exception) if not found — let the service handle None.
        """
        return await User.get_or_none(email=email)

    async def get_by_id(self, user_id: int) -> Optional[User]:
        """
        Fetches a single user by their primary key.
        Returns None if not found.
        """
        return await User.get_or_none(id=user_id)

    async def get_all(
        self,
        limit: int = 20,
        offset: int = 0,
        q: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[List[User], int]:
        """
        Fetches a paginated, filtered list of users.
        Returns a tuple of (list of users, total count) for building PaginatedResponse.

        Args:
            limit:     Max number of rows to return.
            offset:    Number of rows to skip (for pagination).
            q:         Search string matched against full_name or email (case-insensitive).
            role:      Filter by UserRole enum value.
            is_active: Filter by active/inactive status.
        """
        query = User.all()

        # Full-text search across name and email
        if q:
            query = query.filter(
                Q(full_name__icontains=q) | Q(email__icontains=q)
            )
        if role:
            query = query.filter(role=role)
        if is_active is not None:
            query = query.filter(is_active=is_active)

        total = await query.count()
        users = await query.order_by("-created_at").limit(limit).offset(offset)
        return users, total

    async def get_select(self, q: Optional[str] = None) -> List[User]:
        """
        Returns a lightweight list with only id + full_name fields.
        Used for populating dropdown/select inputs in frontends.
        """
        query = User.filter(is_active=True)
        if q:
            query = query.filter(full_name__icontains=q)
        return await query.only("id", "full_name").order_by("full_name")

    async def update(self, user_id: int, data: dict) -> Optional[User]:
        """
        Applies a partial update to an existing user.
        Only updates the fields present in the data dict (PATCH semantics).
        Returns the updated user, or None if not found.
        """
        user = await self.get_by_id(user_id)
        if user:
            await user.update_from_dict(data)
            await user.save()
            return user
        return None

    async def delete(self, user_id: int) -> bool:
        """
        Soft-deletes a user by setting is_active=False.
        The row is preserved in the database for audit purposes.
        Returns True on success, False if the user was not found.
        """
        user = await self.get_by_id(user_id)
        if user:
            user.is_active = False
            await user.save()
            return True
        return False
