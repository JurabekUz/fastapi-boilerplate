from shared.rbac.catalog import PermissionEnum


class RbacPermission(PermissionEnum):
    READ = "rbac.read", "Rollar va ruxsatlarni ko'rish"
    MANAGE = "rbac.manage", "Rollarni yaratish, tahrirlash va o'chirish"


PERMISSIONS = RbacPermission
