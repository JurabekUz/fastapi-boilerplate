"""Ilovadagi barcha Tortoise app'lar ro'yxati — yagona ro'yxatga olish nuqtasi.

Yangi app qo'shish uchun nomini shu yerga yozing:
  - `models.py` ORM modellar  → `TORTOISE_ORM`ga avtomatik qo'shiladi
  - `router.py` dagi `router`  → `main.py`da avtomatik ulanadi
  - `migrations/<name>/`       → migratsiyalar papkasi

`scripts/new_module.py` yangi modulni shu ro'yxatga o'zi qo'shadi.
"""

# shared/<name>/ — biznesga bog'liq bo'lmagan, lekin DB jadvaliga ega app'lar
SHARED_APPS: tuple[str, ...] = ("rbac", "audit")

# modules/<name>/ — loyihaning biznes modullari
DOMAIN_APPS: tuple[str, ...] = ("users",)


def app_package(name: str) -> str:
    """App nomidan Python paket yo'lini qaytaradi: `users` → `modules.users`."""
    if name in SHARED_APPS:
        return f"shared.{name}"
    if name in DOMAIN_APPS:
        return f"modules.{name}"
    raise KeyError(f"Ro'yxatga olinmagan app: {name}")


ALL_APPS: tuple[str, ...] = SHARED_APPS + DOMAIN_APPS
