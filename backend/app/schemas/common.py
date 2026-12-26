"""Shared schema types for exact Decimal financial serialization."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import PlainSerializer

BucketLiteral = Literal["need", "want", "save"]


def _format_money(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01'))}"


# Always serialize monetary values as exact 2-decimal strings (never JSON floats).
MoneyStr = Annotated[Decimal, PlainSerializer(_format_money, return_type=str, when_used="json")]
