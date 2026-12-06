from decimal import Decimal

from django import forms
from django.forms import inlineformset_factory

from budgets.models import Budget, BudgetProduct, Service
from core.forms import BrazilianCurrencyField


class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ["client", "status", "annotation"]
        labels = {
            "client": "Cliente",
            "status": "Status",
            "annotation": "Observações",
        }
        widgets = {
            "annotation": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        status_field = self.fields["status"]
        if isinstance(status_field, forms.ChoiceField):
            if not self.instance.pk:
                status_field.choices = [
                    (Budget.Status.DRAFT, Budget.Status.DRAFT.label)
                ]
                status_field.initial = Budget.Status.DRAFT
            else:
                allowed = {
                    self.instance.status,
                    *self.instance.get_allowed_next_statuses(),
                }
                status_field.choices = [
                    (value, label)
                    for value, label in Budget.Status.choices
                    if value in allowed
                ]


class ServiceForm(forms.ModelForm):
    value = BrazilianCurrencyField(
        label="Valor (R$)",
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
        error_messages={
            "required": "Informe o valor do serviço.",
            "min_value": "O valor do serviço deve ser maior que R$ 0,00.",
            "max_digits": "O valor excede o limite de 10 dígitos.",
            "max_decimal_places": "Informe no máximo 2 casas decimais.",
        },
        widget=forms.TextInput(
            attrs={
                "inputmode": "numeric",
                "autocomplete": "off",
                "placeholder": "0,00",
                "data-currency-input": "brl",
            }
        ),
    )

    class Meta:
        model = Service
        fields = ["description", "value", "service_type"]
        labels = {
            "description": "Descrição do serviço",
            "service_type": "Tipo",
        }


class BudgetProductForm(forms.ModelForm):
    class Meta:
        model = BudgetProduct
        fields = ["product", "quantity"]
        labels = {
            "product": "Produto",
            "quantity": "Quantidade",
        }
        widgets = {
            "quantity": forms.NumberInput(attrs={"min": "1", "inputmode": "numeric"}),
        }

    def save(self, commit: bool = True):
        instance: BudgetProduct = super().save(commit=False)
        if not instance.pk or "product" in self.changed_data or instance.unit_price is None:
            instance.unit_price = instance.product.price
        if commit:
            instance.save()
        return instance


ServiceFormSet = inlineformset_factory(
    Budget, Service, form=ServiceForm, extra=1, can_delete=True
)

BudgetProductFormSet = inlineformset_factory(
    Budget, BudgetProduct, form=BudgetProductForm, extra=1, can_delete=True
)
