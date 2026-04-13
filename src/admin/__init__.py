# src/admin/__init__.py
# Marks this directory as the 'admin' Python package.
# Files in this package:
#   router.py         — Admin-only REST API endpoints (CRUD on users, etc.)
#   setup.py          — Imports all admin resource files to register them with fastadmin
#   resources/        — One file per model registered in the fastadmin GUI panel
