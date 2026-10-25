from shared.audit.repository import AuditLogRepository
from shared.audit.services import AuditService


def get_audit_service() -> AuditService:
    return AuditService(AuditLogRepository())
