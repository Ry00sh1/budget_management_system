from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError
from django.db import models

from common.forms import PHONE_VALIDATOR
from common.validators import (
    format_cpf_cnpj,
    format_phone,
    is_valid_cnpj,
    is_valid_cpf,
)
from providers.models import ServiceProvider


class Client(models.Model):

    if TYPE_CHECKING:
        service_provider_id: int

    class ClientType(models.TextChoices):
        INDIVIDUAL = "Individual", "Pessoa Física"
        LEGAL_ENTITY = "Legal Entity", "Pessoa Jurídica"

    service_provider = models.ForeignKey(
        ServiceProvider,
        on_delete=models.PROTECT,
        related_name="clients",
    )
    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=254)
    cpf_cnpj = models.CharField(max_length=18)
    telephone_number = models.CharField(
        max_length=15,
        validators=[PHONE_VALIDATOR],
    )
    client_type = models.CharField(max_length=12, choices=ClientType.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["service_provider", "cpf_cnpj"],
                name="unique_client_cpf_cnpj_per_provider",
            )
        ]

    def __str__(self) -> str:
        return self.name

    @property
    def document_label(self) -> str:
        if self.client_type == self.ClientType.LEGAL_ENTITY:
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

        if self.client_type == self.ClientType.INDIVIDUAL and not is_valid_cpf(
            self.cpf_cnpj
        ):
            raise ValidationError(
                {"cpf_cnpj": "Pessoa Física deve informar um CPF válido."}
            )

        if self.client_type == self.ClientType.LEGAL_ENTITY and not is_valid_cnpj(
            self.cpf_cnpj
        ):
            raise ValidationError(
                {"cpf_cnpj": "Pessoa Jurídica deve informar um CNPJ válido."}
            )
