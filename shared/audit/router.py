from typing import Annotated

from fastapi import APIRouter, Depends, Query

from core.context import RequestContext
from shared.audit.dependencies import get_audit_service
from shared.audit.permissions import AuditPermission
from shared.audit.schemas import AuditLogFilters, AuditLogRead
from shared.audit.services import AuditService
from shared.auth import require
from shared.pagination import Page, PageParams, page_params

router = APIRouter(prefix="/audit-logs", tags=["Audit log"])


@router.get("", response_model=Page[AuditLogRead])
async def list_audit_logs(
    ctx: Annotated[RequestContext, Depends(require(AuditPermission.READ))],
    filters: Annotated[AuditLogFilters, Query()],
    params: Annotated[PageParams, Depends(page_params)],
    service: Annotated[AuditService, Depends(get_audit_service)],
):
    return await service.list_logs(ctx, filters, params)
