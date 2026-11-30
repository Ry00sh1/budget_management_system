from django import forms
from django.forms import inlineformset_factory

from budgets.models import Budget, BudgetProduct, Service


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


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ["description", "value", "service_type"]
        labels = {
            "description": "Descrição do serviço",
            "value": "Valor (R$)",
            "service_type": "Tipo",
        }
        widgets = {
            "value": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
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


ServiceFormSet = inlineformset_factory(
    Budget, Service, form=ServiceForm, extra=1, can_delete=True
)

BudgetProductFormSet = inlineformset_factory(
    Budget, BudgetProduct, form=BudgetProductForm, extra=1, can_delete=True
)
