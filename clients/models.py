from django.db import models
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError


class Client(models.Model):

    class ClientType(models.TextChoices):
        INDIVIDUAL = "Individual", "Pessoa Física"
        LEGAL_ENTITY = "Legal Entity", "Pessoa Jurídica"

    name = models.CharField(max_length=100)
    cpf_cnpj = models.CharField(
        unique=True,
        max_length=18,
        validators=[
            RegexValidator(
                regex=r"^\d{11}(\d{3})?$",
            )
        ],
    )
    telephone_number = models.CharField(
        max_length=11, validators=[RegexValidator(regex=r"^\d{10,11}$")]
    )
    client_type = models.CharField(max_length=12, choices=ClientType.choices)
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)

    def __str__(self):
        return f"{self.name}"

    def clean(self):
        super().clean()

        digits = "".join(
            character for character in self.cpf_cnpj if character.isdigit()
        )

        if self.client_type == self.ClientType.INDIVIDUAL and len(digits) != 11:
            raise ValidationError(
                {"cpf_cnpj": "Pessoa Física deve informar um CPF válido."}
            )

        if self.client_type == self.ClientType.LEGAL_ENTITY and len(digits) != 14:
            raise ValidationError(
                {"cpf_cnpj": "Pessoa Jurídica deve informar um CNPJ válido."}
            )
