from django.db import models

class Client(models.Model):
    name = models.CharField(max_length=100)
    cpf_cnpj = models.CharField(max_length=18)
    type = models.CharField(max_length=20)
    telephone_number = models.CharField(max_length=11)
    