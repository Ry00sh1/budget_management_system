from django import forms

from catalog.models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "price", "ncm"]
        labels = {
            "name": "Nome do produto",
            "price": "Preço unitário (R$)",
            "ncm": "Código NCM",
        }
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "off"}),
            "price": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "ncm": forms.TextInput(attrs={"inputmode": "numeric"}),
        }
