from tortoise import fields
from tortoise.models import Model

from shared.audit.enums import ActorType, AuditAction


class AuditLog(Model):
    """Kim, qachon, nimani, qanday o'zgartirdi. Yozuvlar faqat qo'shiladi — tahrirlanmaydi.

    `actor_id` ataylab FK emas: audit `users` moduliga bog'lanmasligi va
    foydalanuvchi o'chirilsa ham tarix saqlanishi kerak.
    """

    id = fields.BigIntField(primary_key=True)
    action = fields.CharEnumField(AuditAction, max_length=32, db_index=True)
    entity = fields.CharField(max_length=64, db_index=True)
    entity_id = fields.CharField(max_length=64, null=True, db_index=True)
    actor_type = fields.CharEnumField(ActorType, max_length=16, default=ActorType.USER)
    actor_id = fields.IntField(null=True, db_index=True)
    changes = fields.JSONField(null=True)
    request_id = fields.CharField(max_length=64, null=True)
    ip_address = fields.CharField(max_length=45, null=True)
    user_agent = fields.CharField(max_length=512, null=True)
    created_at = fields.DatetimeField(auto_now_add=True, db_index=True)

    class Meta:
        table = "audit_logs"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.action} {self.entity}#{self.entity_id}"
