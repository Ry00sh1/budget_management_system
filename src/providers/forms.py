from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from common.validators import digits_only
from providers.models import ServiceProvider


class ProviderLoginForm(AuthenticationForm):
    username = forms.CharField(
        label="E-mail ou usuário",
        widget=forms.TextInput(
            attrs={
                "autocomplete": "username",
                "autocorrect": "off",
                "autocapitalize": "none",
                "spellcheck": "false",
                "enterkeyhint": "next",
            }
        ),
    )
    password = forms.CharField(
        label="Senha",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "enterkeyhint": "done",
            }
        ),
    )


class ServiceProviderForm(forms.ModelForm):
    class Meta:
        model = ServiceProvider
        fields = ["name", "email", "cpf_cnpj", "telephone_number", "provider_type"]
        labels = {
            "name": "Nome completo ou razão social",
            "email": "E-mail",
            "cpf_cnpj": "CPF ou CNPJ",
            "telephone_number": "Telefone com DDD",
            "provider_type": "Tipo de prestador",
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

    def clean_name(self) -> str:
        name = self.cleaned_data.get("name", "").strip()
        if not name:
            raise ValidationError("Informe o nome ou razão social.")
        return name

    def clean_email(self) -> str:
        email = self.cleaned_data.get("email", "").strip().lower()
        user_model = get_user_model()
        conflict_qs = user_model.objects.filter(email__iexact=email)
        if self.instance.pk and self.instance.user_id:
            conflict_qs = conflict_qs.exclude(pk=self.instance.user_id)
        if conflict_qs.exists():
            raise ValidationError("Já existe uma conta cadastrada com este e-mail.")
        return email

    def clean_cpf_cnpj(self) -> str:
        raw = self.cleaned_data.get("cpf_cnpj", "")
        return digits_only(raw)

    def clean_telephone_number(self) -> str:
        raw = self.cleaned_data.get("telephone_number", "")
        return digits_only(raw)

    def save(self, commit: bool = True) -> ServiceProvider:
        provider: ServiceProvider = super().save(commit=False)
        if commit:
            with transaction.atomic():
                provider.save()
                if provider.user_id:
                    user = provider.user
                    if user.email != provider.email:
                        user.email = provider.email
                        user.save(update_fields=["email"])
        return provider


class ProviderRegistrationForm(ServiceProviderForm):
    password1 = forms.CharField(
        label="Senha",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "enterkeyhint": "next",
            }
        ),
    )
    password2 = forms.CharField(
        label="Confirmar senha",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "enterkeyhint": "done",
            }
        ),
    )

    class Meta(ServiceProviderForm.Meta):
        fields = [
            "name",
            "email",
            "cpf_cnpj",
            "telephone_number",
            "provider_type",
            "password1",
            "password2",
        ]

    def clean_password2(self) -> str:
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("As senhas informadas não conferem.")
        if password2:
            validate_password(password2)
        return password2 or ""

    def save(self, commit: bool = True) -> ServiceProvider:
        from django.contrib.auth.models import User

        email = self.cleaned_data["email"]
        password = self.cleaned_data["password1"]

        with transaction.atomic():
            base_username = email
            username = base_username
            counter = 1
            while User.objects.filter(username__iexact=username).exists():
                username = f"{base_username}-{counter}"
                counter += 1

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
            )
            provider: ServiceProvider = super(ServiceProviderForm, self).save(
                commit=False
            )
            provider.user = user
            if commit:
                provider.save()
            return provider
