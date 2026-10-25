from shared.rbac.catalog import PermissionEnum


class UserPermission(PermissionEnum):
    READ = "users.read", "Foydalanuvchilarni ko'rish"
    CREATE = "users.create", "Foydalanuvchi yaratish"
    UPDATE = "users.update", "Foydalanuvchini tahrirlash"
    DEACTIVATE = "users.deactivate", "Foydalanuvchini faolsizlantirish"
    SET_PASSWORD = "users.set_password", "Foydalanuvchiga parol o'rnatish"
    ASSIGN_ROLES = "users.assign_roles", "Foydalanuvchiga rol biriktirish"


PERMISSIONS = UserPermission
