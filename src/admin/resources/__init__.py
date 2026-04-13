# src/admin/resources/__init__.py
# Import all admin resource files here so they are registered with fastadmin.
# Each import triggers the @register() decorator which connects the model
# to the admin GUI panel.
#
# When you add a new module with an admin resource:
#   1. Create src/admin/resources/<your_module>.py
#   2. Add the import below:
#      from . import <your_module>

from . import users  # noqa: F401
