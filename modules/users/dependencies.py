from typing import Annotated

from fastapi import Depends

from modules.users.repository import UserRepository
from modules.users.services import UserService
from shared.audit.dependencies import get_audit_service
from shared.rbac.dependencies import get_role_service


def get_user_service() -> UserService:
    return UserService(UserRepository(), get_role_service(), get_audit_service())


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
