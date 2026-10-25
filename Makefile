.PHONY: install run lint format typecheck arch test check makemigrations migrate superuser module db

install:          ## Bog'liqliklar + pre-commit hook
	uv sync
	uv run pre-commit install

db:               ## Lokal Postgres (docker)
	docker compose up -d db

run:
	uv run uvicorn main:app --reload

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run pyrefly check

arch:             ## Qatlamlar qoidasi (core ← shared ← modules ← admin)
	uv run lint-imports

test:
	uv run pytest

check: lint typecheck arch test   ## CI'dagi barcha tekshiruvlar

makemigrations:
	uv run tortoise makemigrations

migrate:
	uv run tortoise migrate

superuser:        ## make superuser email=admin@example.com
	uv run python -m scripts.create_superuser --email $(email)

module:           ## make module name=products
	uv run python -m scripts.new_module $(name)
