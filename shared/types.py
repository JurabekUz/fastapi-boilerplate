"""JSON'ga aniq formatda chiqadigan Decimal turlari.

Sof `Decimal("1000000")` Pydantic'da `"1E+6"` bo'lib chiqadi — mobil ilovalar
uchun noqulay. Pul va miqdor maydonlarida doim shu turlardan foydalaning.
"""

from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer


def _as_money(value: Decimal) -> str:
    return f"{value:.2f}"


def _as_quantity(value: Decimal) -> str:
    # Postgres "2.0000" qaytaradi — ortiqcha nollarni olib tashlaymiz
    return format(value.normalize(), "f")


Money = Annotated[Decimal, PlainSerializer(_as_money, return_type=str, when_used="json")]
Quantity = Annotated[Decimal, PlainSerializer(_as_quantity, return_type=str, when_used="json")]
