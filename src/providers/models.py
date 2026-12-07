from typing import TYPE_CHECKING

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from common.forms import PHONE_VALIDATOR
from common.validators import (
    format_cpf_cnpj,
    format_phone,
    is_valid_cnpj,
    is_valid_cpf,
)


class ServiceProvider(models.Model):

    if TYPE_CHECKING:
        user_id: int

    class ProviderType(models.TextChoices):
        INDIVIDUAL = "Individual", "Pessoa Física"
        LEGAL_ENTITY = "Legal Entity", "Pessoa Jurídica"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="service_provider",
    )
    name = models.CharField(max_length=100)
    cpf_cnpj = models.CharField(unique=True, max_length=18)
    email = models.EmailField(unique=True, max_length=254)
    telephone_number = models.CharField(
        max_length=15,
        validators=[PHONE_VALIDATOR],
    )
    provider_type = models.CharField(max_length=12, choices=ProviderType.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name

    @property
    def document_label(self) -> str:
        if self.provider_type == self.ProviderType.LEGAL_ENTITY:
            return "CNPJ"
        return "CPF"

    @property
    def formatted_document(self) -> str:
        return format_cpf_cnpj(self.cpf_cnpj)

    @property
    def formatted_phone(self) -> str:
        return format_phone(self.telephone_number)

    def clean(self) -> None:
        super().clean()

        if self.email:
            self.email = self.email.strip().lower()

        if not self.cpf_cnpj:
            return

        if self.provider_type == self.ProviderType.INDIVIDUAL and not is_valid_cpf(
            self.cpf_cnpj
        ):
            raise ValidationError(
                {"cpf_cnpj": "Pessoa Física deve informar um CPF válido."}
            )

        if self.provider_type == self.ProviderType.LEGAL_ENTITY and not is_valid_cnpj(
            self.cpf_cnpj
        ):
            raise ValidationError(
                {"cpf_cnpj": "Pessoa Jurídica deve informar um CNPJ válido."}
            )
