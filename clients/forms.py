from django import forms

from clients.models import Client


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ["name", "cpf_cnpj", "telephone_number", "client_type"]
        labels = {
            "name": "Nome completo ou razão social",
            "cpf_cnpj": "CPF ou CNPJ (somente números)",
            "telephone_number": "Telefone com DDD (somente números)",
            "client_type": "Tipo de cliente",
        }
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "cpf_cnpj": forms.TextInput(attrs={"inputmode": "numeric"}),
            "telephone_number": forms.TextInput(
                attrs={"type": "tel", "inputmode": "numeric"}
            ),
        }
