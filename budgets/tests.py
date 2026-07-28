from django.test import TestCase
from clients.models import Client
from budgets.models import Budget, Service

class BudgetModelTest(TestCase):
    def setUp(self):
        self.client_obj = Client.objects.create(
            name="John Doe",
            cpf_cnpj="12345678901",
            type="PF",
            telephone_number="11999999999"
        )
        self.budget = Budget.objects.create(client=self.client_obj)

    def test_calculate_total_services_price_empty(self):
        self.assertEqual(self.budget.calculate_total_services_price(), 0)

    def test_calculate_total_services_price_with_services(self):
        Service.objects.create(
            budget=self.budget,
            description="Service 1",
            value=150,
            type="Consulting"
        )
        Service.objects.create(
            budget=self.budget,
            description="Service 2",
            value=250,
            type="Maintenance"
        )
        self.assertEqual(self.budget.calculate_total_services_price(), 400)

