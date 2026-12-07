from decimal import Decimal

from django import forms
from django.forms import inlineformset_factory

from budgets.models import Budget, BudgetProduct, Service
from catalog.models import Product
from clients.models import Client
from common.forms import BrazilianCurrencyField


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

    def __init__(self, *args, service_provider=None, **kwargs):
        super().__init__(*args, **kwargs)

        if service_provider is not None:
            if not self.instance.service_provider_id:
                self.instance.service_provider = service_provider
            client_field = self.fields["client"]
            if isinstance(client_field, forms.ModelChoiceField):
                client_field.queryset = Client.objects.filter(
                    service_provider=service_provider
                ).order_by("name")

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
            "product": forms.HiddenInput(attrs={"data-product-value": "true"}),
            "quantity": forms.NumberInput(attrs={"min": "1", "inputmode": "numeric"}),
        }

    def __init__(self, *args, service_provider=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._service_provider = service_provider
        if service_provider is not None:
            product_field = self.fields["product"]
            if isinstance(product_field, forms.ModelChoiceField):
                product_field.queryset = Product.objects.filter(
                    service_provider=service_provider
                ).order_by("name")

    @property
    def selected_product_label(self) -> str:
        if self.is_bound:
            raw_id = self.data.get(self.add_prefix("product"), "")
            if isinstance(raw_id, str) and raw_id.isdigit():
                qs = Product.objects.filter(pk=int(raw_id))
                if self._service_provider is not None:
                    qs = qs.filter(service_provider=self._service_provider)
                return qs.values_list("name", flat=True).first() or ""
            return ""
        if self.instance.pk and self.instance.product_id:
            return self.instance.product.name
        return ""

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
