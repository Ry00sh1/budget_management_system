from django.core.validators import RegexValidator

PHONE_VALIDATOR = RegexValidator(
    regex=r"^\d{10,11}$",
    message="Informe um telefone válido com DDD (10 ou 11 dígitos).",
)


def digits_only(value: str) -> str:
    return "".join(character for character in value if character.isdigit())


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
        remainder = sum(int(d) * weight for d, weight in zip(digits[:check_pos], w)) % 11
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
