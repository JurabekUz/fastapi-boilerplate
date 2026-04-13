# FastAPI Boilerplate

A clean, production-ready FastAPI starter template with async PostgreSQL via **Tortoise ORM**, JWT authentication, role-based access control, and a built-in admin GUI panel.

---

## Tech Stack & Libraries

| Library | Purpose |
|---|---|
| `fastapi` | Web framework — routing, dependency injection, OpenAPI docs |
| `uvicorn` | ASGI server to run the FastAPI app |
| `tortoise-orm[asyncpg]` | Async ORM for PostgreSQL (replaces SQLAlchemy for async projects) |
| `asyncpg` | High-performance async PostgreSQL driver (bundled with tortoise's extra) |
| `pydantic-settings` | Typed settings management from `.env` files |
| `python-jose[cryptography]` | JWT token creation and decoding |
| `passlib[bcrypt]` | Secure password hashing with bcrypt |
| `python-dotenv` | Loads `.env` file into environment at startup |
| `python-multipart` | Enables form data and file upload support in FastAPI |
| `fastadmin[fastapi,tortoise-orm]` | Automatic admin GUI panel at `/admin` |
| **Dev only** | |
| `pytest` | Test runner |
| `pytest-asyncio` | Async test support for Tortoise ORM + FastAPI |
| `httpx` | Async HTTP client used in tests to call API endpoints |
| `asgi-lifespan` | Manages app startup/shutdown during tests |

---

## Project Structure

```
fast_api_boilerplate/
├── pyproject.toml          # Poetry project & dependency config
├── .env.example            # Copy to .env and fill in your values
└── src/
    ├── main.py             # App entry point — routers, lifespan, exception handlers
    ├── config.py           # Pydantic Settings — loads all env vars from .env
    ├── database.py         # Tortoise ORM config dict (models registry)
    │
    ├── common/             # Reusable utilities shared across all modules
    │   ├── exceptions.py   # DomainException hierarchy + global handler
    │   ├── security.py     # bcrypt hashing + JWT encode/decode
    │   ├── schemas.py      # Shared Pydantic schemas (PageParams, PaginatedResponse)
    │   └── permissions.py  # RoleChecker dependency (allow_admin, allow_manager, etc.)
    │
    ├── modules/
    │   └── user/           # Self-contained user feature module
    │       ├── models.py       # Tortoise ORM User model (maps to 'users' table)
    │       ├── schemas.py      # Pydantic request/response schemas
    │       ├── repository.py   # Data access layer — all DB queries live here
    │       ├── services.py     # Business logic layer — orchestrates the repository
    │       ├── dependencies.py # get_current_user() FastAPI dependency (JWT auth)
    │       └── router.py       # HTTP route definitions (thin controllers)
    │
    └── admin/
        ├── router.py           # Admin-only REST API (user CRUD with RBAC)
        ├── setup.py            # Registers admin resources with fastadmin
        └── resources/
            └── users.py        # Fastadmin GUI config for the User model
```

---

## Getting Started

### 1. Prerequisites

- Python 3.12+
- [Poetry](https://python-poetry.org/docs/#installation)
- PostgreSQL running locally (or via Docker)

### 2. Clone and install dependencies

```bash
# Install all dependencies (creates a .venv in the project directory)
poetry install
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your PostgreSQL credentials and a strong SECRET_KEY
```

### 4. Create the database

```bash
# In psql or your DB client:
createdb boilerplate_db
```

### 5. Run the development server

```bash
# DEBUG=True auto-creates tables on startup (no migrations needed for dev)
poetry run uvicorn src.main:app --reload
```

Visit:
- **API docs (Swagger UI):** http://localhost:8000/docs
- **Admin GUI:** http://localhost:8000/admin

---

## Migrations (Production)

In production, use **aerich** for schema migrations instead of `generate_schemas=True`.

```bash
# Initialize aerich (run once)
poetry run aerich init -t src.database.TORTOISE_ORM
poetry run aerich init-db

# After changing a model, generate a new migration:
poetry run aerich migrate --name add_user_avatar

# Apply pending migrations:
poetry run aerich upgrade
```

---

## Adding a New Module

Follow this checklist to add a new feature module (e.g. `product`):

1. Create `src/modules/product/` with:
   - `models.py` — Tortoise ORM model
   - `schemas.py` — Pydantic schemas
   - `repository.py` — DB queries
   - `services.py` — Business logic
   - `router.py` — HTTP routes
2. Register the model in `src/database.py` → `TORTOISE_ORM["apps"]["models"]["models"]`
3. Include the router in `src/main.py`
4. *(Optional)* Add `src/admin/resources/product.py` and import it in `src/admin/setup.py`

---

## Architecture Layers

```
Router (HTTP)  →  Service (Business Logic)  →  Repository (DB)
                        ↕
                  Common: exceptions, security, permissions
```

- **Router**: Validates input shape, calls service, returns response. No logic.
- **Service**: Enforces business rules. Raises `DomainException` on violations.
- **Repository**: Executes Tortoise ORM queries. No business logic.
- **Common**: Shared utilities — not tied to any specific module.

---

## Running Tests

```bash
poetry run pytest
```
