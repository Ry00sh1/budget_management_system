import re
from decimal import Decimal, InvalidOperation

_CURRENCY_BR_RE = re.compile(r"^-?\d{1,3}(?:\.\d{3})*,\d{1,2}$")
_CURRENCY_COMMA_RE = re.compile(r"^-?\d+,\d{1,2}$")
_CURRENCY_DOT_DECIMAL_RE = re.compile(r"^-?\d+\.\d{1,2}$")
_CURRENCY_DOT_THOUSANDS_RE = re.compile(r"^-?\d{1,3}(?:\.\d{3})+$")
_CURRENCY_INTEGER_RE = re.compile(r"^-?\d+$")
_PHONE_DIGITS_RE = re.compile(r"^\d{10,11}$")


def digits_only(value: str) -> str:
    return "".join(character for character in value if character.isdigit())


def is_valid_phone(digits: str) -> bool:
    return bool(_PHONE_DIGITS_RE.match(digits))


def is_valid_cpf(digits: str) -> bool:
    if len(digits) != 11 or not digits.isdigit() or len(set(digits)) == 1:
        return False
    for check_pos in (9, 10):
        total = sum(int(digits[i]) * (check_pos + 1 - i) for i in range(check_pos))
        digit = (total * 10) % 11
        if digit == 10:
            digit = 0
        if digit != int(digits[check_pos]):
            return False
    return True


def is_valid_cnpj(digits: str) -> bool:
    if len(digits) != 14 or not digits.isdigit() or len(set(digits)) == 1:
        return False
    weights = (
        (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2),
        (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2),
    )
    for check_pos, w in zip((12, 13), weights):
        remainder = (
            sum(int(d) * weight for d, weight in zip(digits[:check_pos], w)) % 11
        )
        digit = 0 if remainder < 2 else 11 - remainder
        if digit != int(digits[check_pos]):
            return False
    return True


def format_cpf_cnpj(value: str) -> str:
    digits = digits_only(value)
    if len(digits) == 11:
        return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
    if len(digits) == 14:
        return f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"
    return value


def format_phone(value: str) -> str:
    digits = digits_only(value)
    if len(digits) == 11:
        return f"({digits[:2]}) {digits[2:7]}-{digits[7:]}"
    if len(digits) == 10:
        return f"({digits[:2]}) {digits[2:6]}-{digits[6:]}"
    return value


def format_brl_decimal(value: Decimal) -> str:
    formatted = f"{value:,.2f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def parse_brl_decimal(value: str) -> Decimal:
    raw = value.strip().replace("R$", "").replace("\u00a0", "").replace(" ", "")
    if not raw:
        raise ValueError("Valor monetário vazio.")

    if _CURRENCY_BR_RE.match(raw):
        normalized = raw.replace(".", "").replace(",", ".")
    elif _CURRENCY_COMMA_RE.match(raw):
        normalized = raw.replace(",", ".")
    elif _CURRENCY_DOT_DECIMAL_RE.match(raw) or _CURRENCY_INTEGER_RE.match(raw):
        normalized = raw
    elif _CURRENCY_DOT_THOUSANDS_RE.match(raw):
        normalized = raw.replace(".", "")
    else:
        raise ValueError(
            "Informe um valor válido com até duas casas decimais (ex.: 45,90)."
        )

    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(
            "Informe um valor válido com até duas casas decimais (ex.: 45,90)."
        ) from exc
