from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise.fields.base import OnDelete
from tortoise import fields

class Migration(migrations.Migration):
    initial = True

    operations = [
        ops.CreateModel(
            name='Role',
            fields=[
                ('created_at', fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ('updated_at', fields.DatetimeField(auto_now=True, auto_now_add=False)),
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('name', fields.CharField(unique=True, max_length=100)),
                ('description', fields.TextField(null=True, unique=False)),
                ('is_system', fields.BooleanField(default=False)),
            ],
            options={'table': 'roles', 'app': 'rbac', 'pk_attr': 'id'},
            bases=['TimestampMixin', 'Model'],
        ),
        ops.CreateModel(
            name='RolePermission',
            fields=[
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('role', fields.ForeignKeyField('rbac.Role', source_field='role_id', db_constraint=True, to_field='id', related_name='permissions', on_delete=OnDelete.CASCADE)),
                ('code', fields.CharField(db_index=True, max_length=100)),
            ],
            options={'table': 'role_permissions', 'app': 'rbac', 'unique_together': (('role', 'code'),), 'pk_attr': 'id'},
            bases=['Model'],
        ),
    ]
