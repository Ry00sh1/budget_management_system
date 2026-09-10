from django import forms
from django.forms import inlineformset_factory
from budgets.models import Budget, Service, BudgetProduct


class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ["client", "annotation", "status"]


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ["description", "value", "service_type"]


class BudgetProductForm(forms.ModelForm):
    class Meta:
        model = BudgetProduct
        fields = ["product", "quantity"]


ServiceFormSet = inlineformset_factory(
    Budget, Service, form=ServiceForm, extra=1, can_delete=True
)

BudgetProductFormSet = inlineformset_factory(
    Budget, BudgetProduct, form=BudgetProductForm, extra=1, can_delete=True
)
