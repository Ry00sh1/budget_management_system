from django.db import models

class Client(models.Model):

    class Type(models.TextChoices):
        INDIVIDUAL = "Individual", "Pessoa Física"
        LEGAL_ENTITY = "Legal Entity", "Pessoa Jurídica"

    name = models.CharField(max_length=100)
    cpf_cnpj = models.CharField(max_length=18)
    telephone_number = models.CharField(max_length=11)
    type = models.CharField(
        max_length=12,
        choices=Type.choices
        )
    