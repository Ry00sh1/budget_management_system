from decimal import Decimal

from django import forms

from catalog.models import Product
from common.forms import BrazilianCurrencyField


class ProductForm(forms.ModelForm):
    price = BrazilianCurrencyField(
        label="Preço unitário (R$)",
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
        help_text="Digite os números; as casas decimais são exibidas automaticamente.",
        error_messages={
            "required": "Informe o preço unitário do produto.",
            "min_value": "O preço unitário deve ser maior que R$ 0,00.",
            "max_digits": "O preço unitário excede o limite de 10 dígitos.",
            "max_decimal_places": "Informe no máximo 2 casas decimais.",
        },
        widget=forms.TextInput(
            attrs={
                "inputmode": "numeric",
                "autocomplete": "off",
                "autocorrect": "off",
                "autocapitalize": "none",
                "spellcheck": "false",
                "enterkeyhint": "next",
                "placeholder": "0,00",
                "data-currency-input": "brl",
            }
        ),
    )

    class Meta:
        model = Product
        fields = ["name", "price", "ncm"]
        labels = {
            "name": "Nome do produto",
            "ncm": "Código NCM (opcional)",
        }
        help_texts = {
            "ncm": "Opcional. Se informado, deve conter exatamente 8 dígitos numéricos.",
        }
        error_messages = {
            "name": {
                "required": "Informe o nome do produto.",
                "max_length": "O nome do produto deve ter no máximo 100 caracteres.",
            },
        }
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "autocomplete": "off",
                    "enterkeyhint": "next",
                }
            ),
            "ncm": forms.TextInput(
                attrs={
                    "inputmode": "numeric",
                    "maxlength": "8",
                    "pattern": r"\d{8}",
                    "autocomplete": "off",
                    "autocorrect": "off",
                    "autocapitalize": "none",
                    "spellcheck": "false",
                    "enterkeyhint": "done",
                    "placeholder": "Ex.: 84713012",
                    "data-ncm-input": "true",
                }
            ),
        }
