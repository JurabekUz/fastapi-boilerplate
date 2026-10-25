from shared.rbac.catalog import PermissionEnum


class AuditPermission(PermissionEnum):
    READ = "audit.read", "Audit logni ko'rish"


PERMISSIONS = AuditPermission
