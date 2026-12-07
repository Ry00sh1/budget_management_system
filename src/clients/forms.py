from django import forms
from django.core.exceptions import ValidationError

from clients.models import Client
from common.validators import digits_only


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ["name", "email", "cpf_cnpj", "telephone_number", "client_type"]
        labels = {
            "name": "Nome completo ou razão social",
            "email": "E-mail",
            "cpf_cnpj": "CPF ou CNPJ",
            "telephone_number": "Telefone com DDD",
            "client_type": "Tipo de cliente",
        }
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(
                attrs={
                    "autocomplete": "email",
                    "autocorrect": "off",
                    "autocapitalize": "none",
                    "spellcheck": "false",
                }
            ),
            "cpf_cnpj": forms.TextInput(attrs={"inputmode": "numeric"}),
            "telephone_number": forms.TextInput(
                attrs={"type": "tel", "inputmode": "numeric"}
            ),
        }

    def __init__(self, *args, service_provider=None, **kwargs):
        super().__init__(*args, **kwargs)
        if service_provider is not None and not self.instance.service_provider_id:
            self.instance.service_provider = service_provider

    def clean_name(self) -> str:
        name = self.cleaned_data.get("name", "").strip()
        if not name:
            raise ValidationError("Informe o nome ou razão social do cliente.")
        return name

    def clean_email(self) -> str:
        return self.cleaned_data.get("email", "").strip().lower()

    def clean_cpf_cnpj(self) -> str:
        raw = self.cleaned_data.get("cpf_cnpj", "")
        digits = digits_only(raw)
        if digits and self.instance.service_provider_id:
            qs = Client.objects.filter(
                service_provider_id=self.instance.service_provider_id,
                cpf_cnpj=digits,
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError(
                    "Já existe um cliente cadastrado com este CPF/CNPJ."
                )
        return digits

    def clean_telephone_number(self) -> str:
        raw = self.cleaned_data.get("telephone_number", "")
        return digits_only(raw)
