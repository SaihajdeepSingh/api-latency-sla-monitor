import re
from datetime import date
from decimal import Decimal

NUMBER_PATTERN = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", re.ASCII)
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
MAX_MAGNITUDE = 1000


class InputError(Exception):
    pass


def parse_date(text: str, where: str) -> date:
    if DATE_PATTERN.fullmatch(text):
        try:
            return date.fromisoformat(text)
        except ValueError:
            pass
    raise InputError(f"{where}: invalid date {text!r}, expected a real YYYY-MM-DD date")


def check_text(value: object, name: str, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{where}: {name} must be a non-empty string")
    value = value.strip()
    if not value.isprintable():
        raise InputError(f"{where}: {name} contains control or unprintable characters")
    return value


def check_number(value: Decimal, name: str, where: str, maximum: int | None = None) -> Decimal:
    if not value.is_finite():
        raise InputError(f"{where}: {name} must be finite")
    if value.is_zero():
        return Decimal(0)
    if value < 0:
        raise InputError(f"{where}: {name} must not be negative")
    if maximum is not None and value > maximum:
        raise InputError(f"{where}: {name} must be between 0 and {maximum}")
    exponent = value.as_tuple().exponent
    if abs(value.adjusted()) > MAX_MAGNITUDE or abs(exponent) > MAX_MAGNITUDE:
        raise InputError(f"{where}: {name} is outside the supported size or precision")
    return value


def parse_number(text: str, name: str, where: str, maximum: int | None = None) -> Decimal:
    if not NUMBER_PATTERN.fullmatch(text):
        raise InputError(f"{where}: {name} is not a finite number: {text!r}")
    try:
        value = Decimal(text)
    except ArithmeticError:
        raise InputError(f"{where}: {name} is not a supported number") from None
    return check_number(value, name, where, maximum)


def check_json_number(value: object, name: str, where: str, maximum: int | None = None) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        raise InputError(f"{where}: {name} must be a number")
    return check_number(Decimal(value), name, where, maximum)


def check_integer(value: object, name: str, where: str, minimum: int) -> int:
    if type(value) is not int or value < minimum:
        raise InputError(f"{where}: {name} must be an integer >= {minimum}")
    return value
