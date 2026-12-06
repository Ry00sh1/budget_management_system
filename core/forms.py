import re
from decimal import Decimal, InvalidOperation

from django import forms
from django.core.exceptions import ValidationError

_CURRENCY_BR_RE = re.compile(r"^-?\d{1,3}(?:\.\d{3})*,\d{1,2}$")
_CURRENCY_COMMA_RE = re.compile(r"^-?\d+,\d{1,2}$")
_CURRENCY_DOT_DECIMAL_RE = re.compile(r"^-?\d+\.\d{1,2}$")
_CURRENCY_DOT_THOUSANDS_RE = re.compile(r"^-?\d{1,3}(?:\.\d{3})+$")
_CURRENCY_INTEGER_RE = re.compile(r"^-?\d+$")


def format_brl_decimal(value: Decimal) -> str:
    formatted = f"{value:,.2f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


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

        if _CURRENCY_BR_RE.match(raw):
            normalized = raw.replace(".", "").replace(",", ".")
        elif _CURRENCY_COMMA_RE.match(raw):
            normalized = raw.replace(",", ".")
        elif _CURRENCY_DOT_DECIMAL_RE.match(raw) or _CURRENCY_INTEGER_RE.match(raw):
            normalized = raw
        elif _CURRENCY_DOT_THOUSANDS_RE.match(raw):
            normalized = raw.replace(".", "")
        else:
            raise ValidationError(
                "Informe um valor válido com até duas casas decimais (ex.: 45,90).",
                code="invalid",
            )

        try:
            return Decimal(normalized)
        except InvalidOperation as exc:
            raise ValidationError(
                "Informe um valor válido com até duas casas decimais (ex.: 45,90).",
                code="invalid",
            ) from exc
