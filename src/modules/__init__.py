# src/modules/__init__.py
# Marks this directory as the 'modules' Python package.
# Each subdirectory is a self-contained feature module with its own:
#   models.py / repository.py / services.py / schemas.py / router.py
#
# To add a new module:
#   1. Create a new folder: src/modules/<your_module>/
#   2. Add the above files following the same pattern as user/
#   3. Register the model in src/database.py
#   4. Include the router in src/main.py
