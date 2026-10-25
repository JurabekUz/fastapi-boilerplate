# FastAPI Boilerplate

Production uchun tayyor FastAPI shabloni: aniq qatlamli arxitektura, dinamik RBAC, audit log
va AI agentlar bilan ishlash uchun yozilgan qoidalar.

**Stack:** Python 3.12 · FastAPI · Tortoise ORM 1.x · PostgreSQL · Pydantic v2 · fastadmin · uv

> **Branch'lar:** `main` — `src/` ichidagi minimal variant. `direct` (shu branch) — kod loyiha
> ildizida, `core/` · `shared/` · `modules/` qatlamlari bilan.

## Imkoniyatlar

- **Arxitektura qoidalari CI'da tekshiriladi.** Qatlamlar yo'nalishi (`core ← shared ← modules ← admin`) import-linter bilan, modul ichidagi qoidalar (router repository'ga murojaat qilmaydi, servis `fastapi`ni bilmaydi) testlar bilan.
- **Autentifikatsiya:** JWT access + refresh token, argon2 parol hash.
- **RBAC:** ruxsatlar kodda e'lon qilinadi (`PermissionEnum`), rollar esa DB'da va API orqali boshqariladi. Privilege escalation'dan himoya bor, `is_superuser` mavjud.
- **`RequestContext`:** "kim va nima qila oladi" ma'lumoti servisga aniq argument sifatida uzatiladi. Shuning uchun servis router, background task va testdan bir xil chaqiriladi.
- **Audit log:** har bir yozish amalida aktyor, IP, request_id va faqat o'zgargan maydonlar saqlanadi, maxfiy qiymatlar yashiriladi. Audit amal bilan bitta tranzaksiyada yoziladi.
- **Yagona xatolik formati:** barqaror `code` va `request_id` bilan. Har bir javobda `X-Request-ID` sarlavhasi bor.
- **Pagination, qidiruv, filtr va saralash** (oq ro'yxat bo'yicha) uchun qayta ishlatiladigan yordamchilar.
- **Bildirishnomalar:** Telegram, ERROR loglarni Telegram'ga yuborish.
- **Fayl yuklash:** `storage/media`ga xavfsiz saqlanadi.
- **fastadmin GUI** (`/admin`), unga faqat superuser kiradi.
- **Modul generatori:** `make module name=products` 7 fayl, migratsiya papkasi va testlarni yaratadi.
- **Tooling:** ruff, pyrefly, pre-commit, GitHub Actions CI, Docker. Testlar haqiqiy PostgreSQL'da ishlaydi.

## Talablar

- [uv](https://docs.astral.sh/uv/) — `curl -LsSf https://astral.sh/uv/install.sh | sh`. Python 3.12'ni uv o'zi o'rnatadi.
- Docker (lokal PostgreSQL uchun) yoki o'zingizning PostgreSQL 15+ serveringiz.

## Tez boshlash

```bash
cp .env.example .env                    # kerak bo'lsa SECRET_KEY va DB_* ni o'zgartiring
make install                            # uv sync + pre-commit hook
make db                                 # PostgreSQL docker'da, port 5436
make migrate
make superuser email=admin@example.com  # parol interaktiv so'raladi
make run
```

- API hujjati: http://localhost:8000/docs
- Admin panel: http://localhost:8000/admin
- Tekshiruv: `curl localhost:8000/ready` → `{"status":"ok"}`

Birinchi qadamlar: `POST /api/v1/auth/login` orqali token oling, `POST /api/v1/roles` bilan rol yarating
(`GET /api/v1/permissions` mavjud ruxsatlarni ko'rsatadi) va `PUT /api/v1/users/{id}/roles` bilan uni foydalanuvchiga biriktiring.

## Struktura

```
core/          Infratuzilma: config, registry, database, exceptions, security, context, logging
shared/        Qayta ishlatiladigan qismlar: auth, rbac, audit, notifications, files, pagination, filters
modules/       Biznes modullar (namuna: users)
admin/         fastadmin resurslari
migrations/    migrations/<app>/ — Tortoise migratsiyalari
storage/       logs/ va media/ (git'ga kirmaydi)
scripts/       create_superuser, new_module
tests/         pytest + test_architecture.py
main.py        create_app() — barcha qatlamlar shu yerda ulanadi
```

Har bir qatlam va fayl nimaga javob berishi [AGENTS.md](AGENTS.md)da batafsil yozilgan.

## Buyruqlar

| Buyruq | Vazifasi |
|---|---|
| `make run` | Dev server (`--reload`) |
| `make check` | ruff + pyrefly + import-linter + pytest (CI bilan bir xil) |
| `make test` | Faqat testlar (`uv run pytest tests/users -k login`) |
| `make format` | ruff bilan avtomatik tuzatish va formatlash |
| `make module name=products` | Yangi modul skeleti + `core/registry.py`ga qo'shadi |
| `make makemigrations` / `make migrate` | Migratsiya yaratish / qo'llash |
| `make superuser email=...` | Superuser yaratish |

## Yangi modul qo'shish

```bash
make module name=products       # modules/products/, migrations/products/, tests/products/
# models.py va schemas.py'ni moslang
make makemigrations             # migrations/products/0001_*.py'ni o'qib tekshiring
make migrate
make check
```

Router, ruxsatlar va audit avtomatik ulanadi. `main.py`ga qo'lda hech narsa qo'shilmaydi.

## Testlar

Testlar `TEST_DATABASE_URL` bo'yicha alohida bazani yaratadi, har testdan keyin jadvallarni tozalaydi
va sessiya oxirida bazani o'chiradi. Ishga tushirishdan oldin `make db` kerak.

## Docker

```bash
docker compose --profile app up --build   # db + app; app ishga tushishda migratsiyalarni qo'llaydi
```

Production uchun `ENVIRONMENT=production` va kamida 32 belgili `SECRET_KEY` o'rnating.
Bu rejimda `/docs` o'chadi va media'ni nginx berishi kerak.

## Konfiguratsiya

Barcha sozlamalar `core/config.py`da, qiymatlar `.env`dan olinadi. To'liq ro'yxat izohlari bilan
[.env.example](.env.example)da.

## Hujjatlar

[AGENTS.md](AGENTS.md) — loyihaning yagona qoidalar manbai. Unda arxitektura, `RequestContext`,
RBAC, API konsepsiyasi (URL, javob formati, xatoliklar), ma'lumotlar bazasi va migratsiyalar,
Python uslubi, testlar va AI agent uchun ish tartibi yozilgan. `CLAUDE.md` uni import qiladi.
