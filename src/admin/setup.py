"""
src/admin/setup.py

Admin Panel Resource Registry.
This file imports all admin resource modules, triggering their @register() decorators.
Import this file once in main.py with: import src.admin.setup  # noqa

To add a new module's admin resource:
  1. Create src/admin/resources/<module_name>.py  (copy from resources/users.py)
  2. Add the import below
"""

from .resources import users  # noqa: F401

# Add more as you build new modules:
# from .resources import products   # noqa: F401
# from .resources import orders     # noqa: F401
