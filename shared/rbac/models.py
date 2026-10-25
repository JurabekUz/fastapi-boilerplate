from tortoise import fields
from tortoise.models import Model

from shared.models import TimestampMixin


class Role(TimestampMixin, Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(max_length=100, unique=True)
    description = fields.TextField(null=True)
    # Tizim roli — o'chirib bo'lmaydi (masalan, seed qilingan "Administrator")
    is_system = fields.BooleanField(default=False)

    permissions: fields.ReverseRelation["RolePermission"]

    class Meta:
        table = "roles"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class RolePermission(Model):
    id = fields.IntField(primary_key=True)
    role: fields.ForeignKeyRelation[Role] = fields.ForeignKeyField(
        "rbac.Role", related_name="permissions", on_delete=fields.OnDelete.CASCADE
    )
    code = fields.CharField(max_length=100, db_index=True)

    class Meta:
        table = "role_permissions"
        unique_together = (("role", "code"),)

    def __str__(self) -> str:
        return self.code
