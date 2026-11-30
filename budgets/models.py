from typing import TYPE_CHECKING
from django.db import models
from clients.models import Client
from catalog.models import Product
from django.db.models import Sum
from decimal import Decimal
from django.core.validators import MinValueValidator, MinLengthValidator


class Service(models.Model):

    class ServiceType(models.TextChoices):
        PREVENTIVE = "Preventive", "Preventivo"
        CORRECTIVE = "Corrective", "Corretivo"

    budget = models.ForeignKey(
        "Budget", on_delete=models.CASCADE, related_name="services"
    )
    description = models.CharField(max_length=200, validators=[MinLengthValidator(5)])
    value = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    service_type = models.CharField(max_length=12, choices=ServiceType)
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)

    def __str__(self):
        return self.description


class BudgetProduct(models.Model):
    budget = models.ForeignKey(
        "Budget", on_delete=models.CASCADE, related_name="products"
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="budgets"
    )
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)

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
    product = models.ManyToManyField(Product, through="BudgetProduct")
    annotation = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)

    def __str__(self):
        return f"{self.pk}"

    @property
    def services_total(self) -> Decimal:
        result = self.services.aggregate(total=Sum("value"))["total"]
        return result if result is not None else Decimal("0.00")

    @property
    def products_total(self) -> Decimal:
        return sum(
            (item.total_price for item in self.products.select_related("product")),
            Decimal("0.00"),
        )

    @property
    def total(self) -> Decimal:
        return self.services_total + self.products_total
