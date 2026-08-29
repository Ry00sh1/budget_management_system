from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from budgets.models import Budget, BudgetProduct, Service
from catalog.models import Product
from clients.models import Client


class BudgetModelTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.budget = Budget.objects.create(client=self.customer)

    def test_str_returns_primary_key_as_text(self):
        self.assertEqual(str(self.budget), str(self.budget.pk))

    def test_status_defaults_to_draft(self):
        self.assertEqual(self.budget.status, Budget.Status.DRAFT)

    def test_created_and_updated_at_are_set_on_create(self):
        self.assertIsNotNone(self.budget.created_at)
        self.assertIsNotNone(self.budget.updated_at)


class ServiceModelTests(TestCase):
    def setUp(self):
        client = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.budget = Budget.objects.create(client=client)

    def test_str_returns_description(self):
        service = Service(
            budget=self.budget,
            description="Manutencao preventiva",
            value=Decimal("150.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )

        self.assertEqual(str(service), "Manutencao preventiva")

    def test_description_must_have_at_least_five_characters(self):
        service = Service(
            budget=self.budget,
            description="ABC",
            value=Decimal("150.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )

        with self.assertRaises(ValidationError):
            service.full_clean()

    def test_value_must_be_positive(self):
        service = Service(
            budget=self.budget,
            description="Manutencao preventiva",
            value=Decimal("0.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )

        with self.assertRaises(ValidationError):
            service.full_clean()

    def test_created_and_updated_at_are_set_on_create(self):
        service = Service.objects.create(
            budget=self.budget,
            description="Manutencao preventiva",
            value=Decimal("150.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )

        self.assertIsNotNone(service.created_at)
        self.assertIsNotNone(service.updated_at)


class BudgetProductModelTests(TestCase):
    def setUp(self):
        client = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        budget = Budget.objects.create(client=client)
        product = Product.objects.create(
            name="Notebook", price=Decimal("2500.00"), ncm="84713012"
        )
        self.budget_product = BudgetProduct.objects.create(
            budget=budget, product=product, quantity=2
        )

    def test_total_price_multiplies_quantity_by_product_price(self):
        self.assertEqual(self.budget_product.total_price, Decimal("5000.00"))

    def test_quantity_must_be_at_least_one(self):
        self.budget_product.quantity = 0

        with self.assertRaises(ValidationError):
            self.budget_product.full_clean()

    def test_created_and_updated_at_are_set_on_create(self):
        self.assertIsNotNone(self.budget_product.created_at)
        self.assertIsNotNone(self.budget_product.updated_at)
