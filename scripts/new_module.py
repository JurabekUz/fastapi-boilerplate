"""Yangi biznes modul skeletini yaratadi va `core/registry.py`ga qo'shadi.

    uv run python -m scripts.new_module products              # model: Product
    uv run python -m scripts.new_module categories --model Category

Yaratiladi:
    modules/<name>/{models,schemas,permissions,repository,services,dependencies,router}.py
    migrations/<name>/__init__.py
    tests/<name>/test_<name>_api.py
Keyin: `make makemigrations && make migrate`.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "core" / "registry.py"

TEMPLATES: dict[str, str] = {
    "__init__.py": "",
    "models.py": """from tortoise import fields
from tortoise.models import Model

from shared.models import TimestampMixin


class $Model(TimestampMixin, Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(max_length=255)

    class Meta:
        table = "$name"

    def __str__(self) -> str:
        return self.name
""",
    "schemas.py": """from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class ${Model}Create(BaseModel):
    name: Name


class ${Model}Update(BaseModel):
    name: Name | None = None


class ${Model}Read(BaseModel):
    id: int
    name: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ${Model}Filters(BaseModel):
    q: str | None = Field(None, description="Nomi bo'yicha qidiruv")
    ordering: str | None = Field(None, description="created_at, name (oldiga `-` — kamayish)")
""",
    "repository.py": """from typing import Any

from modules.$name.models import $Model
from shared.filters import apply_ordering, apply_search
from shared.pagination import paginate

ORDERING_FIELDS = ("created_at", "name")


class ${Model}Repository:
    async def create(self, data: dict[str, Any]) -> $Model:
        return await $Model.create(**data)

    async def get_by_id(self, ${var}_id: int) -> $Model | None:
        return await $Model.get_or_none(id=${var}_id)

    async def get_page(
        self, *, q: str | None, ordering: str | None, limit: int, offset: int
    ) -> tuple[list[$Model], int]:
        query = apply_search($Model.all(), q, "name")
        query = apply_ordering(query, ordering, ORDERING_FIELDS)
        return await paginate(query, limit, offset)

    async def update(self, $var: $Model, data: dict[str, Any]) -> $Model:
        $var.update_from_dict(data)
        await $var.save(update_fields=[*data.keys(), "updated_at"])
        return $var

    async def delete(self, $var: $Model) -> None:
        await $var.delete()
""",
    "permissions.py": """from shared.rbac.catalog import PermissionEnum


class ${Model}Permission(PermissionEnum):
    READ = "$name.read", "$Model: ko'rish"
    CREATE = "$name.create", "$Model: yaratish"
    UPDATE = "$name.update", "$Model: tahrirlash"
    DELETE = "$name.delete", "$Model: o'chirish"


PERMISSIONS = ${Model}Permission
""",
    "services.py": """from tortoise.transactions import in_transaction

from core.context import RequestContext
from core.exceptions import NotFoundException
from modules.$name.models import $Model
from modules.$name.permissions import ${Model}Permission
from modules.$name.repository import ${Model}Repository
from modules.$name.schemas import ${Model}Create, ${Model}Filters, ${Model}Read, ${Model}Update
from shared.audit import AuditAction, AuditService, diff
from shared.pagination import Page, PageParams

AUDIT_ENTITY = "$var"


class ${Model}Service:
    def __init__(self, repo: ${Model}Repository, audit: AuditService) -> None:
        self.repo = repo
        self.audit = audit

    async def get(self, ctx: RequestContext, ${var}_id: int) -> $Model:
        ctx.require(${Model}Permission.READ)
        return await self._get(${var}_id)

    async def list_${name}(
        self, ctx: RequestContext, filters: ${Model}Filters, params: PageParams
    ) -> Page[${Model}Read]:
        ctx.require(${Model}Permission.READ)
        items, total = await self.repo.get_page(
            **filters.model_dump(), limit=params.size, offset=params.offset
        )
        return Page[${Model}Read].build(items, total, params)

    async def create(self, ctx: RequestContext, data: ${Model}Create) -> $Model:
        ctx.require(${Model}Permission.CREATE)
        async with in_transaction():
            $var = await self.repo.create(data.model_dump())
            await self.audit.record(ctx, AuditAction.CREATE, AUDIT_ENTITY, $var.id, changes=data.model_dump())
        return $var

    async def update(self, ctx: RequestContext, ${var}_id: int, data: ${Model}Update) -> $Model:
        ctx.require(${Model}Permission.UPDATE)
        $var = await self._get(${var}_id)
        before = {"name": $var.name}
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return $var
        async with in_transaction():
            $var = await self.repo.update($var, changes)
            await self.audit.record(
                ctx, AuditAction.UPDATE, AUDIT_ENTITY, $var.id, changes=diff(before, {"name": $var.name})
            )
        return $var

    async def delete(self, ctx: RequestContext, ${var}_id: int) -> None:
        ctx.require(${Model}Permission.DELETE)
        $var = await self._get(${var}_id)
        async with in_transaction():
            await self.repo.delete($var)
            await self.audit.record(
                ctx, AuditAction.DELETE, AUDIT_ENTITY, ${var}_id, changes={"name": $var.name}
            )

    async def _get(self, ${var}_id: int) -> $Model:
        $var = await self.repo.get_by_id(${var}_id)
        if $var is None:
            raise NotFoundException(f"$Model topilmadi (ID {${var}_id})", code="${CODE}_NOT_FOUND")
        return $var
""",
    "dependencies.py": """from typing import Annotated

from fastapi import Depends

from modules.$name.repository import ${Model}Repository
from modules.$name.services import ${Model}Service
from shared.audit.dependencies import get_audit_service


def get_${var}_service() -> ${Model}Service:
    return ${Model}Service(${Model}Repository(), get_audit_service())


${Model}ServiceDep = Annotated[${Model}Service, Depends(get_${var}_service)]
""",
    "router.py": """from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from core.context import RequestContext
from modules.$name.dependencies import ${Model}ServiceDep
from modules.$name.permissions import ${Model}Permission as P
from modules.$name.schemas import ${Model}Create, ${Model}Filters, ${Model}Read, ${Model}Update
from shared.auth import require
from shared.pagination import Page, PageParams, page_params

router = APIRouter(prefix="/$url", tags=["$Model"])


@router.get("", response_model=Page[${Model}Read])
async def list_${name}(
    ctx: Annotated[RequestContext, Depends(require(P.READ))],
    filters: Annotated[${Model}Filters, Query()],
    params: Annotated[PageParams, Depends(page_params)],
    service: ${Model}ServiceDep,
):
    return await service.list_${name}(ctx, filters, params)


@router.post("", response_model=${Model}Read, status_code=status.HTTP_201_CREATED)
async def create_$var(
    data: ${Model}Create,
    ctx: Annotated[RequestContext, Depends(require(P.CREATE))],
    service: ${Model}ServiceDep,
):
    return await service.create(ctx, data)


@router.get("/{${var}_id}", response_model=${Model}Read)
async def get_$var(
    ${var}_id: int,
    ctx: Annotated[RequestContext, Depends(require(P.READ))],
    service: ${Model}ServiceDep,
):
    return await service.get(ctx, ${var}_id)


@router.patch("/{${var}_id}", response_model=${Model}Read)
async def update_$var(
    ${var}_id: int,
    data: ${Model}Update,
    ctx: Annotated[RequestContext, Depends(require(P.UPDATE))],
    service: ${Model}ServiceDep,
):
    return await service.update(ctx, ${var}_id, data)


@router.delete("/{${var}_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_$var(
    ${var}_id: int,
    ctx: Annotated[RequestContext, Depends(require(P.DELETE))],
    service: ${Model}ServiceDep,
) -> None:
    await service.delete(ctx, ${var}_id)
""",
}

TEST_TEMPLATE = """from httpx import AsyncClient

from modules.$name.permissions import ${Model}Permission as P
from tests.factories import auth_headers, make_user

URL = "/api/v1/$url"


async def test_${var}_crud(client: AsyncClient) -> None:
    headers = auth_headers(await make_user(permissions=list(P)))

    created = await client.post(URL, json={"name": "Birinchi"}, headers=headers)
    assert created.status_code == 201, created.text
    ${var}_id = created.json()["id"]

    listed = await client.get(URL, params={"q": "bir"}, headers=headers)
    assert listed.json()["total"] == 1

    updated = await client.patch(f"{URL}/{${var}_id}", json={"name": "Yangi"}, headers=headers)
    assert updated.json()["name"] == "Yangi"

    deleted = await client.delete(f"{URL}/{${var}_id}", headers=headers)
    assert deleted.status_code == 204
    assert (await client.get(f"{URL}/{${var}_id}", headers=headers)).status_code == 404


async def test_${var}_requires_permission(client: AsyncClient) -> None:
    assert (await client.get(URL)).status_code == 401
    reader = auth_headers(await make_user(permissions=[P.READ]))
    assert (await client.post(URL, json={"name": "X"}, headers=reader)).status_code == 403
"""


def singular(name: str) -> str:
    if name.endswith("ies"):
        return name[:-3] + "y"
    if name.endswith(("ses", "xes")):
        return name[:-2]
    return name.removesuffix("s")


def register(name: str) -> None:
    source = REGISTRY.read_text()
    match = re.search(r"DOMAIN_APPS: tuple\[str, \.\.\.\] = \((.*?)\)", source, re.DOTALL)
    if match is None:
        raise SystemExit("core/registry.py ichida DOMAIN_APPS topilmadi")
    apps = re.findall(r'"([a-z_]+)"', match.group(1))
    if name in apps:
        return
    body = "".join(f'\n    "{app}",' for app in [*apps, name])
    REGISTRY.write_text(source[: match.start(1)] + body + "\n" + source[match.end(1) :])


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("name", help="Modul nomi, snake_case ko'plikda: products, order_items")
    parser.add_argument("--model", help="Model klass nomi (standart: nomdan birlik shakl)")
    args = parser.parse_args()

    name: str = args.name
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise SystemExit("Modul nomi snake_case bo'lishi kerak")
    var = singular(name)
    model = args.model or "".join(part.capitalize() for part in var.split("_"))
    context = {
        "name": name,
        "var": var,
        "Model": model,
        "CODE": var.upper(),
        "url": name.replace("_", "-"),
    }

    module_dir = ROOT / "modules" / name
    if module_dir.exists():
        raise SystemExit(f"{module_dir.relative_to(ROOT)} allaqachon mavjud")

    files = {
        module_dir / filename: Template(text).substitute(context) for filename, text in TEMPLATES.items()
    }
    files[ROOT / "migrations" / name / "__init__.py"] = ""
    files[ROOT / "tests" / name / "__init__.py"] = ""
    files[ROOT / "tests" / name / f"test_{name}_api.py"] = Template(TEST_TEMPLATE).substitute(context)

    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        print(f"  + {path.relative_to(ROOT)}")

    # Qator uzunligi modul nomiga bog'liq — yaratilgan kodni loyiha formatiga keltiramiz
    subprocess.run([sys.executable, "-m", "ruff", "format", "--quiet", *map(str, files)], check=False)  # noqa: S603

    register(name)
    print(f"  ~ core/registry.py — DOMAIN_APPS'ga '{name}' qo'shildi")
    print("\nKeyingi qadam: make makemigrations && make migrate")


if __name__ == "__main__":
    main()
