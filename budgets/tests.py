from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from budgets.forms import BudgetProductFormSet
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


class BudgetTotalsAndViewTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        self.product = Product.objects.create(
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )

    def test_budget_totals_on_empty_and_populated_budget(self):
        budget = Budget.objects.create(client=self.customer)
        self.assertEqual(budget.services_total, Decimal("0.00"))
        self.assertEqual(budget.products_total, Decimal("0.00"))
        self.assertEqual(budget.total, Decimal("0.00"))

        Service.objects.create(
            budget=budget,
            description="Manutencao preventiva",
            value=Decimal("200.00"),
            service_type=Service.ServiceType.PREVENTIVE,
        )
        BudgetProduct.objects.create(
            budget=budget,
            product=self.product,
            quantity=2,
        )

        self.assertEqual(budget.services_total, Decimal("200.00"))
        self.assertEqual(budget.products_total, Decimal("5000.00"))
        self.assertEqual(budget.total, Decimal("5200.00"))

    def test_budget_create_get_uses_budget_product_formset(self):
        response = self.client.get(reverse("budget_create"))

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(
            response.context["budgetproduct_formset"], BudgetProductFormSet
        )

    def test_budget_create_post_saves_services_and_products_and_displays_detail(self):
        response = self.client.post(
            reverse("budget_create"),
            {
                "client": self.customer.pk,
                "status": Budget.Status.SENT,
                "annotation": "Entrega prevista em 5 dias uteis.",
                "services-TOTAL_FORMS": "1",
                "services-INITIAL_FORMS": "0",
                "services-MIN_NUM_FORMS": "0",
                "services-MAX_NUM_FORMS": "1000",
                "services-0-description": "Instalacao de sistema",
                "services-0-value": "350.00",
                "services-0-service_type": Service.ServiceType.PREVENTIVE,
                "products-TOTAL_FORMS": "1",
                "products-INITIAL_FORMS": "0",
                "products-MIN_NUM_FORMS": "0",
                "products-MAX_NUM_FORMS": "1000",
                "products-0-product": self.product.pk,
                "products-0-quantity": "2",
            },
        )

        budget = Budget.objects.get()
        self.assertRedirects(response, reverse("budget_detail", args=[budget.pk]))
        self.assertEqual(budget.services.count(), 1)
        self.assertEqual(budget.products.count(), 1)
        self.assertEqual(budget.total, Decimal("5350.00"))

        detail_response = self.client.get(reverse("budget_detail", args=[budget.pk]))
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "Instalacao de sistema")
        self.assertContains(detail_response, "Notebook")
        self.assertContains(detail_response, "5350")

    def test_budget_list_status_filter_update_and_delete(self):
        draft = Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)
        confirmed = Budget.objects.create(
            client=self.customer, status=Budget.Status.CONFIRMED
        )

        list_response = self.client.get(
            reverse("budget_list"), {"status": Budget.Status.CONFIRMED}
        )
        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, f"#{confirmed.pk}")
        self.assertNotContains(list_response, f"#{draft.pk}")

        update_response = self.client.post(
            reverse("budget_update", args=[draft.pk]),
            {
                "client": self.customer.pk,
                "status": Budget.Status.CONFIRMED,
                "annotation": "Aprovado pelo cliente.",
                "services-TOTAL_FORMS": "0",
                "services-INITIAL_FORMS": "0",
                "services-MIN_NUM_FORMS": "0",
                "services-MAX_NUM_FORMS": "1000",
                "products-TOTAL_FORMS": "0",
                "products-INITIAL_FORMS": "0",
                "products-MIN_NUM_FORMS": "0",
                "products-MAX_NUM_FORMS": "1000",
            },
        )
        self.assertRedirects(update_response, reverse("budget_detail", args=[draft.pk]))
        draft.refresh_from_db()
        self.assertEqual(draft.status, Budget.Status.CONFIRMED)

        delete_response = self.client.post(reverse("budget_delete", args=[draft.pk]))
        self.assertRedirects(delete_response, reverse("budget_list"))
        self.assertFalse(Budget.objects.filter(pk=draft.pk).exists())
