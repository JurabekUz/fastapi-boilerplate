from typing import Annotated

from fastapi import Depends

from shared.audit.dependencies import get_audit_service
from shared.rbac.repository import RoleRepository
from shared.rbac.services import RoleService


def get_role_service() -> RoleService:
    return RoleService(RoleRepository(), get_audit_service())


RoleServiceDep = Annotated[RoleService, Depends(get_role_service)]
