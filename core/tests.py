from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from budgets.models import Budget
from catalog.models import Product
from clients.models import Client


class HomeViewTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        Product.objects.create(
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )
        Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)
        Budget.objects.create(client=self.customer, status=Budget.Status.CONFIRMED)

    def test_home_renders_dashboard_with_counts(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/home.html")
        self.assertEqual(response.context["clients_count"], 1)
        self.assertEqual(response.context["products_count"], 1)
        self.assertEqual(response.context["draft_budgets_count"], 1)
        self.assertEqual(response.context["confirmed_budgets_count"], 1)
        self.assertEqual(response.context["total_budgets_count"], 2)
        self.assertContains(response, "Maria Silva")
