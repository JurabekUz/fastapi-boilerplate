"""Modul ichidagi qatlam qoidalari — kod review'da emas, CI'da ushlanadi.

Qatlamlar orasidagi yo'nalish (`core ← shared ← modules ← admin ← main`)
import-linter bilan tekshiriladi (`make arch`). Bu test esa har bir app
ichidagi va app'lar orasidagi qoidalarni tekshiradi.
"""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
APP_DIRS = sorted(p for base in ("modules", "shared") for p in (ROOT / base).iterdir() if p.is_dir())

# Boshqa modulning faqat shu qismlariga murojaat qilish mumkin (Service → Service)
CROSS_MODULE_ALLOWED = {"services", "schemas", "dependencies", "permissions", "enums"}

# fayl → import qilish taqiqlangan qatlamlar (o'z app'i ichida)
FORBIDDEN_LAYERS = {
    "router": {"repository", "models"},
    "schemas": {"models", "repository", "services"},
    "repository": {"schemas", "services", "router", "dependencies"},
    "services": {"router", "dependencies"},
    "models": {"schemas", "repository", "services", "router", "dependencies"},
    # Barg qatlamlar — app ichidan hech narsaga bog'lanmaydi
    "enums": {"models", "schemas", "repository", "services", "router", "dependencies", "permissions"},
    "permissions": {"models", "schemas", "repository", "services", "router", "dependencies", "enums"},
}

FORBIDDEN_IN_SERVICES = {"fastapi"}


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def _cases() -> list[tuple[Path, str]]:
    return [(app_dir, f.stem) for app_dir in APP_DIRS for f in app_dir.glob("*.py")]


@pytest.mark.parametrize(("app_dir", "layer"), _cases(), ids=lambda v: getattr(v, "name", v))
def test_layer_rules(app_dir: Path, layer: str) -> None:
    base, app = app_dir.parent.name, app_dir.name
    violations: list[str] = []

    for name in _imports(app_dir / f"{layer}.py"):
        parts = name.split(".")
        if parts[0] in FORBIDDEN_IN_SERVICES and layer == "services":
            violations.append(f"services HTTP qatlamini bilmasligi kerak: {name}")

        if parts[0] not in ("modules", "shared") or len(parts) < 3:
            continue
        target_base, target_app, target_layer = parts[0], parts[1], parts[2]
        own_app = target_base == base and target_app == app
        if base == target_base == "modules" and not own_app and target_layer not in CROSS_MODULE_ALLOWED:
            violations.append(f"boshqa modulning {target_layer} qatlamiga murojaat: {name}")
        if own_app and target_layer in FORBIDDEN_LAYERS.get(layer, set()):
            violations.append(f"{layer} → {target_layer} taqiqlangan: {name}")

    assert not violations, f"{base}/{app}/{layer}.py:\n  " + "\n  ".join(violations)


def test_every_registered_app_has_migrations_package() -> None:
    from core.registry import ALL_APPS

    missing = [name for name in ALL_APPS if not (ROOT / "migrations" / name / "__init__.py").exists()]
    assert not missing, f"migrations/<app>/__init__.py yo'q: {missing}"
