from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise.fields.base import OnDelete
from tortoise import fields

class Migration(migrations.Migration):
    initial = True
    # M2M (user_roles) uchun Tortoise bog'liqlikni avtomatik qo'shmaydi
    dependencies = [('rbac', '0001_initial')]

    operations = [
        ops.CreateModel(
            name='User',
            fields=[
                ('created_at', fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ('updated_at', fields.DatetimeField(auto_now=True, auto_now_add=False)),
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('full_name', fields.CharField(max_length=255)),
                ('email', fields.CharField(unique=True, db_index=True, max_length=255)),
                ('hashed_password', fields.CharField(max_length=255)),
                ('is_active', fields.BooleanField(default=True)),
                ('is_superuser', fields.BooleanField(default=False)),
                ('roles', fields.ManyToManyField('rbac.Role', unique=True, db_constraint=True, through='user_roles', forward_key='role_id', backward_key='user_id', related_name='users', on_delete=OnDelete.CASCADE)),
            ],
            options={'table': 'users', 'app': 'users', 'pk_attr': 'id'},
            bases=['TimestampMixin', 'Model'],
        ),
    ]
