from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


def _is_valid_cpf(digits: str) -> bool:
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


def _is_valid_cnpj(digits: str) -> bool:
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


class Client(models.Model):

    class ClientType(models.TextChoices):
        INDIVIDUAL = "Individual", "Pessoa Física"
        LEGAL_ENTITY = "Legal Entity", "Pessoa Jurídica"

    name = models.CharField(max_length=100)
    cpf_cnpj = models.CharField(
        unique=True,
        max_length=18,
    )
    telephone_number = models.CharField(
        max_length=15,
        validators=[
            RegexValidator(
                regex=r"^\d{10,11}$",
                message="Informe um telefone válido com DDD (10 ou 11 dígitos).",
            )
        ],
    )
    client_type = models.CharField(max_length=12, choices=ClientType.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name}"

    def clean(self):
        super().clean()

        if not self.cpf_cnpj:
            return

        if self.client_type == self.ClientType.INDIVIDUAL and not _is_valid_cpf(
            self.cpf_cnpj
        ):
            raise ValidationError(
                {"cpf_cnpj": "Pessoa Física deve informar um CPF válido."}
            )

        if self.client_type == self.ClientType.LEGAL_ENTITY and not _is_valid_cnpj(
            self.cpf_cnpj
        ):
            raise ValidationError(
                {"cpf_cnpj": "Pessoa Jurídica deve informar um CNPJ válido."}
            )
