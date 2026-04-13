# src/modules/user/__init__.py
# Marks this directory as the 'user' module Python package.
# Files in this module:
#   models.py      — Tortoise ORM database model (User table schema)
#   schemas.py     — Pydantic validation schemas for requests and responses
#   repository.py  — Data access layer (raw DB queries, no business logic)
#   services.py    — Business logic layer (orchestrates repository calls)
#   dependencies.py — FastAPI Depends() functions (JWT authentication)
#   router.py      — HTTP route definitions (thin controllers)
