import re
from decimal import Decimal, InvalidOperation


def to_float(value):
    if not isinstance(value, str):
        raise ValueError("amount")
    value = value.strip()
    if not re.fullmatch(r"\d+\.\d{2}", value):
        raise ValueError("amount")
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise ValueError("amount")
    if amount <= 0:
        raise ValueError("amount")
    return float(amount)


def round_rupees(value):
    if isinstance(value, str):
        if not re.fullmatch(r"\d+\.\d{2}", value.strip()):
            raise ValueError("amount")
        return round(float(Decimal(value.strip())), 2)
    return round(float(value), 2)


def as_money(value):
    return f"{round_rupees(value):.2f}"
