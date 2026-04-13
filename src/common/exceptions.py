"""
src/common/exceptions.py

Centralized custom exception classes for the entire application.
All business/domain errors should subclass DomainException so they are
caught by the global handler registered in main.py.

Usage:
    raise DomainException("This email is already registered.")
    raise EntityNotFoundException("User not found.")
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse


class DomainException(Exception):
    """
    Base class for all business logic errors.
    Raise this (or a subclass) whenever a domain rule is violated.
    The global handler will return a 400 JSON response automatically.
    """

    def __init__(self, message: str):
        self.message = message


class EntityNotFoundException(DomainException):
    """
    Raised when a requested resource does not exist in the database.
    The global handler will return a 404 JSON response.
    """
    pass


class PermissionDeniedException(DomainException):
    """
    Raised when a user attempts an action they are not authorized to perform.
    The global handler will return a 403 JSON response.
    """
    pass


async def domain_exception_handler(request: Request, exc: DomainException):
    """
    Global FastAPI exception handler for all DomainException subclasses.
    Maps each exception type to the correct HTTP status code.
    Register this in main.py with: app.add_exception_handler(DomainException, domain_exception_handler)
    """
    if isinstance(exc, EntityNotFoundException):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, PermissionDeniedException):
        status_code = status.HTTP_403_FORBIDDEN
    else:
        status_code = status.HTTP_400_BAD_REQUEST

    return JSONResponse(
        status_code=status_code,
        content={"error": exc.__class__.__name__, "message": exc.message},
    )
