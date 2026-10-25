# FastAPI Boilerplate — `direct` layout

FastAPI · Tortoise ORM 1.x · PostgreSQL · Pydantic v2 · fastadmin · uv · Python 3.12

Kod `src/` ichida emas, loyiha ildizida: `core/ → shared/ → modules/ → admin/ → main.py`.
Ichida: JWT (access + refresh), DB'dagi rollar + kodda e'lon qilingan ruxsatlar (RBAC),
`RequestContext`, audit log, bildirishnomalar (Telegram), fayl yuklash, yagona xatolik formati,
modul generatori va arxitektura qoidalarini CI'da tekshirish.

## Tez boshlash

```bash
cp .env.example .env          # SECRET_KEY'ni almashtiring
make install                  # uv sync + pre-commit hook
make db                       # Postgres (docker, port 5436)
make migrate
make superuser email=admin@example.com
make run                      # http://localhost:8000/docs, http://localhost:8000/admin
```

## Hujjatlar

**[AGENTS.md](AGENTS.md)** — arxitektura, `RequestContext`, RBAC, API konsepsiyasi, ma'lumotlar
bazasi va migratsiyalar, Python uslubi, testlar. Odamlar va AI agentlar uchun yagona qoidalar manbai
(`CLAUDE.md` uni import qiladi).

## Asosiy buyruqlar

```bash
make check                    # ruff + pyrefly + import-linter + pytest (CI bilan bir xil)
make module name=products     # yangi modul skeleti
make makemigrations && make migrate
```
