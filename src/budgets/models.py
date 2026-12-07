from decimal import Decimal
from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError
from django.core.validators import MinLengthValidator, MinValueValidator
from django.db import models

from budgets.domain import (
    ALLOWED_STATUS_TRANSITIONS,
    DELETABLE_STATUSES,
    EDITABLE_STATUSES,
    FINALIZED_STATUSES,
    BudgetDomainError,
    calculate_budget_totals,
    calculate_line_total,
    ensure_editable,
    get_allowed_next_statuses as domain_allowed_next_statuses,
    is_deletable_status,
    is_editable_status,
    is_finalized_status,
    validate_new_budget_status,
    validate_status_transition,
)
from catalog.models import Product
from clients.models import Client
from providers.models import ServiceProvider


class Service(models.Model):

    if TYPE_CHECKING:
        budget_id: int | None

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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.description

    def clean(self):
        super().clean()
        if self.budget_id:
            persisted_status = (
                Budget.objects.filter(pk=self.budget_id)
                .values_list("status", flat=True)
                .first()
            )
            if persisted_status and not is_editable_status(persisted_status):
                raise ValidationError(
                    "Não é possível alterar serviços de um orçamento fora do status Rascunho."
                )


class BudgetProduct(models.Model):

    if TYPE_CHECKING:
        budget_id: int | None
        product_id: int | None

    budget = models.ForeignKey(
        "Budget", on_delete=models.CASCADE, related_name="products"
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="budgets"
    )
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.product.name} (x{self.quantity})"

    def clean(self):
        super().clean()
        if self.budget_id:
            persisted_status = (
                Budget.objects.filter(pk=self.budget_id)
                .values_list("status", flat=True)
                .first()
            )
            if persisted_status and not is_editable_status(persisted_status):
                raise ValidationError(
                    "Não é possível alterar produtos de um orçamento fora do status Rascunho."
                )
        if (
            self.budget_id
            and self.product_id
            and self.product.service_provider_id != self.budget.service_provider_id
        ):
            raise ValidationError(
                {
                    "product": (
                        "O produto selecionado não pertence ao prestador de serviços."
                    )
                }
            )
        if self.unit_price is None and self.product_id:
            self.unit_price = self.product.price

    def save(self, *args, **kwargs):
        if self.unit_price is None and self.product_id:
            self.unit_price = self.product.price
        super().save(*args, **kwargs)

    @property
    def total_price(self) -> Decimal:
        price = self.unit_price if self.unit_price is not None else self.product.price
        return calculate_line_total(self.quantity, price)


class Budget(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Rascunho"
        SENT = "SENT", "Enviado"
        NF_CONFIRMED = "NF_CONFIRMED", "Emissão de NF Confirmada"
        NF_ISSUED = "NF_ISSUED", "NF Emitida"
        CANCELLED = "CANCELLED", "Cancelado"

    if TYPE_CHECKING:
        client_id: int | None
        service_provider_id: int | None
        services: models.Manager[Service]
        products: models.Manager[BudgetProduct]

        def get_status_display(self) -> str: ...

    ALLOWED_STATUS_TRANSITIONS = ALLOWED_STATUS_TRANSITIONS
    EDITABLE_STATUSES = EDITABLE_STATUSES
    DELETABLE_STATUSES = DELETABLE_STATUSES
    FINALIZED_STATUSES = FINALIZED_STATUSES

    service_provider = models.ForeignKey(
        ServiceProvider,
        on_delete=models.PROTECT,
        related_name="budgets",
    )
    client = models.ForeignKey(Client, on_delete=models.PROTECT)
    annotation = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.pk}"

    @property
    def is_editable(self) -> bool:
        return is_editable_status(self.status)

    @property
    def is_deletable(self) -> bool:
        return is_deletable_status(self.status)

    @property
    def is_finalized(self) -> bool:
        return is_finalized_status(self.status)

    @property
    def can_download_pdf(self) -> bool:
        return True

    def get_allowed_next_statuses(self) -> tuple[str, ...]:
        return domain_allowed_next_statuses(self.status)

    def clean(self):
        super().clean()

        if (
            self.service_provider_id
            and self.client_id
            and self.client.service_provider_id != self.service_provider_id
        ):
            raise ValidationError(
                {
                    "client": (
                        "O cliente selecionado não pertence ao prestador de serviços."
                    )
                }
            )

        if self.status not in self.Status.values:
            return

        if self.pk is None:
            try:
                validate_new_budget_status(self.status)
            except BudgetDomainError as exc:
                raise ValidationError({"status": str(exc)}) from exc
            return

        previous = (
            Budget.objects.filter(pk=self.pk)
            .values("status", "client_id", "annotation", "service_provider_id")
            .first()
        )
        if previous is None:
            return

        previous_status = previous["status"]
        try:
            validate_status_transition(previous_status, self.status)
        except BudgetDomainError as exc:
            raise ValidationError({"status": str(exc)}) from exc

        if not is_editable_status(previous_status):
            client_changed = self.client_id != previous["client_id"]
            provider_changed = (
                self.service_provider_id != previous["service_provider_id"]
            )
            annotation_changed = (self.annotation or "") != (
                previous["annotation"] or ""
            )
            if client_changed or provider_changed or annotation_changed:
                try:
                    ensure_editable(previous_status)
                except BudgetDomainError as exc:
                    raise ValidationError(str(exc)) from exc

    @property
    def services_total(self) -> Decimal:
        return calculate_budget_totals(
            (service.value for service in self.services.all()),
            (),
        ).services_total

    @property
    def products_total(self) -> Decimal:
        return calculate_budget_totals(
            (),
            (item.total_price for item in self.products.all()),
        ).products_total

    @property
    def total(self) -> Decimal:
        return calculate_budget_totals(
            (service.value for service in self.services.all()),
            (item.total_price for item in self.products.all()),
        ).total
