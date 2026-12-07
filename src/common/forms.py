from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

from common.validators import format_brl_decimal, parse_brl_decimal

PHONE_VALIDATOR = RegexValidator(
    regex=r"^\d{10,11}$",
    message="Informe um telefone válido com DDD (10 ou 11 dígitos).",
)


class BrazilianCurrencyField(forms.DecimalField):
    def prepare_value(self, value):
        if isinstance(value, Decimal):
            return format_brl_decimal(value)
        return super().prepare_value(value)

    def to_python(self, value):
        if value in self.empty_values:
            return None

        if isinstance(value, Decimal):
            return value

        raw = str(value).strip().replace("R$", "").replace("\u00a0", "").replace(" ", "")
        if not raw:
            return None

        try:
            return parse_brl_decimal(raw)
        except ValueError as exc:
            raise ValidationError(str(exc), code="invalid") from exc
