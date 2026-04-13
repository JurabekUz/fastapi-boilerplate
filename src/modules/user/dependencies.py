"""
src/modules/user/dependencies.py

FastAPI dependency functions for the User module.
These are injected into route handlers via Depends().

get_current_user:
  Reads the Bearer token from the Authorization header,
  decodes it, and returns the User object from the database.
  Raises 401 if the token is missing, invalid, or expired.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.common.security import decode_access_token

from .repository import UserRepository

# HTTPBearer adds a simple "Authorize" button to Swagger UI.
# The user pastes their token (without "Bearer" prefix) and all guarded endpoints use it.
security_scheme = HTTPBearer()


async def get_current_user(
    auth: HTTPAuthorizationCredentials = Depends(security_scheme),
    repo: UserRepository = Depends(lambda: UserRepository()),
):
    """
    Extracts and validates the JWT from the Authorization header.

    Flow:
        1. HTTPBearer extracts the raw token string.
        2. decode_access_token() validates the signature and expiry.
        3. The "sub" claim (email) is used to fetch the User from the DB.
        4. Returns the User ORM object — available as a typed dependency in routes.

    Raises:
        HTTP 401 if the token is invalid, expired, or the user no longer exists.
    """
    token = auth.credentials

    invalid_credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Decode and validate the JWT — returns None on any failure
    payload = decode_access_token(token)
    if payload is None:
        raise invalid_credentials_exception

    # Extract the subject from the token payload (set during login)
    email: str = payload.get("sub")
    if not email:
        raise invalid_credentials_exception

    # Verify the user still exists and is active in the database
    user = await repo.get_by_email(email)
    if user is None or not user.is_active:
        raise invalid_credentials_exception

    return user
