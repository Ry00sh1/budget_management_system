from typing import TYPE_CHECKING
from django.db import models
from clients.models import Client
from catalog.models import Product
from django.db.models import Sum

class Service(models.Model):
    budget = models.ForeignKey('Budget', on_delete=models.CASCADE, related_name="services")
    description = models.CharField(max_length=200)
    value = models.IntegerField()
    type = models.CharField(max_length=12)

class BudgetProduct(models.Model):
    budget = models.ForeignKey('Budget', on_delete=models.CASCADE, related_name="products")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="budgets")
    quantity = models.PositiveIntegerField(default=1)

    @property
    def total_price(self):
        return self.quantity * self.product.price

class Budget(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "rascunho"
        SENT = "SENT", "enviado"
        CONFIRMED = "CONFIRMED", "confirmado"
        CANCELLED = "CANCELLED", "cancelado"

    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    produtos = models.ManyToManyField(Product, through='BudgetProduct')
    annotation = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )