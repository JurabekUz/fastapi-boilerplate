"""
src/common/schemas.py

Reusable Pydantic schemas shared across multiple modules.
Import these instead of re-defining pagination/response wrappers per module.
"""

from typing import Generic, List, TypeVar

from pydantic import BaseModel, ConfigDict, Field

# Generic type placeholder for the items in a paginated response
T = TypeVar("T")


class PageParams(BaseModel):
    """
    Query parameters for pagination.
    Use as a FastAPI Depends() in your endpoint:
        async def list_items(page_params: PageParams = Depends()):
    """
    page: int = Field(1, ge=1, description="Page number, starts at 1")
    size: int = Field(20, ge=1, le=100, description="Number of items per page (max 100)")

    @property
    def offset(self) -> int:
        """Calculates the SQL OFFSET value from the page number and page size."""
        return (self.page - 1) * self.size


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Standard paginated response wrapper.
    Use as response_model=PaginatedResponse[YourSchema] in your router.
    """
    items: List[T]
    total: int          # Total count of matching records in the DB
    page: int           # Current page number
    size: int           # Page size (items per page)
    pages: int          # Total number of pages

    model_config = ConfigDict(from_attributes=True)


class BaseSelect(BaseModel):
    """
    Minimal schema for lightweight dropdown/select responses.
    Only exposes id and name — useful for FK selector inputs.
    """
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)
