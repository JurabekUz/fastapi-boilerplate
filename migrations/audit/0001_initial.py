from tortoise import migrations
from tortoise.migrations import operations as ops
import functools
from json import dumps, loads
from shared.audit.enums import ActorType, AuditAction
from tortoise import fields

class Migration(migrations.Migration):
    initial = True

    operations = [
        ops.CreateModel(
            name='AuditLog',
            fields=[
                ('id', fields.BigIntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('action', fields.CharEnumField(db_index=True, description='CREATE: create\nUPDATE: update\nDELETE: delete\nLOGIN: login\nLOGIN_FAILED: login_failed\nPASSWORD_CHANGE: password_change', enum_type=AuditAction, max_length=32)),
                ('entity', fields.CharField(db_index=True, max_length=64)),
                ('entity_id', fields.CharField(null=True, db_index=True, max_length=64)),
                ('actor_type', fields.CharEnumField(default=ActorType.USER, description='USER: user\nSYSTEM: system\nANONYMOUS: anonymous', enum_type=ActorType, max_length=16)),
                ('actor_id', fields.IntField(null=True, db_index=True)),
                ('changes', fields.JSONField(null=True, encoder=functools.partial(dumps, separators=(',', ':')), decoder=loads)),
                ('request_id', fields.CharField(null=True, max_length=64)),
                ('ip_address', fields.CharField(null=True, max_length=45)),
                ('user_agent', fields.CharField(null=True, max_length=512)),
                ('created_at', fields.DatetimeField(db_index=True, auto_now=False, auto_now_add=True)),
            ],
            options={'table': 'audit_logs', 'app': 'audit', 'pk_attr': 'id', 'table_description': "Kim, qachon, nimani, qanday o'zgartirdi. Yozuvlar faqat qo'shiladi — tahrirlanmaydi."},
            bases=['Model'],
        ),
    ]
