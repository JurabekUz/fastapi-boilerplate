from tortoise import fields
from tortoise.models import Model

from shared.models import TimestampMixin
from shared.rbac.models import Role


class User(TimestampMixin, Model):
    id = fields.IntField(primary_key=True)
    full_name = fields.CharField(max_length=255)
    email = fields.CharField(max_length=255, unique=True, db_index=True)
    hashed_password = fields.CharField(max_length=255)
    # Faol emas — tizimga kira olmaydi, lekin yozuv va tarix saqlanadi
    is_active = fields.BooleanField(default=True)
    # Barcha ruxsat tekshiruvlaridan o'tadi. API orqali o'rnatilmaydi — faqat skript/admin panel.
    is_superuser = fields.BooleanField(default=False)
    roles: fields.ManyToManyRelation[Role] = fields.ManyToManyField(
        "rbac.Role", related_name="users", through="user_roles", forward_key="role_id", backward_key="user_id"
    )

    class Meta:
        table = "users"

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"
