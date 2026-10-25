"""Superuser yaratish (yoki mavjud foydalanuvchini superuser qilish).

    uv run python -m scripts.create_superuser --email admin@example.com --name "Admin"
Parol interaktiv so'raladi (shell tarixida qolmasligi uchun).
"""

import argparse
import asyncio
import getpass

from tortoise import Tortoise

from core.database import TORTOISE_ORM
from core.security import hash_password
from modules.users.models import User


async def create_superuser(email: str, full_name: str, password: str) -> None:
    await Tortoise.init(config=TORTOISE_ORM)
    try:
        user, created = await User.update_or_create(
            email=email.lower(),
            defaults={
                "full_name": full_name,
                "hashed_password": hash_password(password),
                "is_superuser": True,
                "is_active": True,
            },
        )
        print(f"{'Yaratildi' if created else 'Yangilandi'}: {user}")
    finally:
        await Tortoise.close_connections()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="Super Admin")
    args = parser.parse_args()

    password = getpass.getpass("Parol: ")
    if len(password) < 8:
        raise SystemExit("Parol kamida 8 belgidan iborat bo'lishi kerak")
    if password != getpass.getpass("Parolni takrorlang: "):
        raise SystemExit("Parollar mos emas")
    asyncio.run(create_superuser(args.email, args.name, password))


if __name__ == "__main__":
    main()
