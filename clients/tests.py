from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from budgets.models import Budget
from clients.models import Client

VALID_CPF_1 = "52998224725"
VALID_CPF_2 = "11144477735"
VALID_CNPJ_1 = "11222333000181"
VALID_CNPJ_2 = "11444777000161"


class ClientModelTests(TestCase):
    def test_str_returns_client_name(self):
        client = Client(
            name="Maria Silva",
            cpf_cnpj=VALID_CPF_1,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )

        self.assertEqual(str(client), "Maria Silva")

    def test_created_and_updated_at_are_timezone_aware_datetimes(self):
        client = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj=VALID_CPF_1,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )

        self.assertTrue(timezone.is_aware(client.created_at))
        self.assertTrue(timezone.is_aware(client.updated_at))

    def test_individual_client_requires_valid_cpf_check_digits(self):
        for invalid_cpf in (VALID_CNPJ_1, "12345678901", "11111111111", "12345"):
            client = Client(
                name="Maria Silva",
                cpf_cnpj=invalid_cpf,
                telephone_number="11987654321",
                client_type=Client.ClientType.INDIVIDUAL,
            )

            with self.assertRaises(ValidationError) as context:
                client.full_clean()

            self.assertIn("cpf_cnpj", context.exception.message_dict)
            self.assertEqual(
                context.exception.message_dict["cpf_cnpj"],
                ["Pessoa Física deve informar um CPF válido."],
            )

    def test_legal_entity_client_requires_valid_cnpj_check_digits(self):
        for invalid_cnpj in (VALID_CPF_1, "12345678000199", "00000000000000", "12345"):
            client = Client(
                name="Empresa Exemplo LTDA",
                cpf_cnpj=invalid_cnpj,
                telephone_number="11987654321",
                client_type=Client.ClientType.LEGAL_ENTITY,
            )

            with self.assertRaises(ValidationError) as context:
                client.full_clean()

            self.assertIn("cpf_cnpj", context.exception.message_dict)
            self.assertEqual(
                context.exception.message_dict["cpf_cnpj"],
                ["Pessoa Jurídica deve informar um CNPJ válido."],
            )


class ClientViewTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj=VALID_CPF_1,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )

    def test_list_view_renders_and_filters_by_query_including_masked_document(self):
        Client.objects.create(
            name="Empresa Norte LTDA",
            cpf_cnpj=VALID_CNPJ_1,
            telephone_number="1133334444",
            client_type=Client.ClientType.LEGAL_ENTITY,
        )

        response = self.client.get(reverse("client_list"), {"q": "Norte"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Empresa Norte LTDA")
        self.assertNotContains(response, "Maria Silva")

        masked_response = self.client.get(
            reverse("client_list"), {"q": "529.982.247-25"}
        )
        self.assertEqual(masked_response.status_code, 200)
        self.assertContains(masked_response, "Maria Silva")
        self.assertNotContains(masked_response, "Empresa Norte LTDA")

    def test_create_client_via_post_normalizes_masked_cpf_and_phone(self):
        response = self.client.post(
            reverse("client_create"),
            {
                "name": "Carlos Pereira",
                "cpf_cnpj": "111.444.777-35",
                "telephone_number": "(11) 91234-5678",
                "client_type": Client.ClientType.INDIVIDUAL,
            },
        )
        self.assertRedirects(response, reverse("client_list"))
        created = Client.objects.get(cpf_cnpj=VALID_CPF_2)
        self.assertEqual(created.telephone_number, "11912345678")

    def test_detail_update_and_delete_client(self):
        detail_response = self.client.get(
            reverse("client_detail", args=[self.customer.pk])
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "Maria Silva")

        update_response = self.client.post(
            reverse("client_update", args=[self.customer.pk]),
            {
                "name": "Maria Souza",
                "cpf_cnpj": self.customer.cpf_cnpj,
                "telephone_number": self.customer.telephone_number,
                "client_type": Client.ClientType.INDIVIDUAL,
            },
        )
        self.assertRedirects(update_response, reverse("client_list"))
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.name, "Maria Souza")

        delete_response = self.client.post(
            reverse("client_delete", args=[self.customer.pk])
        )
        self.assertRedirects(delete_response, reverse("client_list"))
        self.assertFalse(Client.objects.filter(pk=self.customer.pk).exists())

    def test_delete_client_linked_to_budget_is_blocked_by_protect(self):
        Budget.objects.create(client=self.customer)

        response = self.client.post(reverse("client_delete", args=[self.customer.pk]))
        self.assertRedirects(response, reverse("client_detail", args=[self.customer.pk]))
        self.assertTrue(Client.objects.filter(pk=self.customer.pk).exists())
        self.assertEqual(Budget.objects.filter(client=self.customer).count(), 1)

    def test_search_by_cpf_cnpj_and_reject_duplicate_or_invalid_client(self):
        Client.objects.create(
            name="Empresa Norte LTDA",
            cpf_cnpj=VALID_CNPJ_1,
            telephone_number="1133334444",
            client_type=Client.ClientType.LEGAL_ENTITY,
        )

        doc_response = self.client.get(reverse("client_list"), {"q": VALID_CNPJ_1})
        self.assertEqual(doc_response.status_code, 200)
        self.assertContains(doc_response, "Empresa Norte LTDA")
        self.assertNotContains(doc_response, "Maria Silva")

        duplicate_response = self.client.post(
            reverse("client_create"),
            {
                "name": "Outro Cliente",
                "cpf_cnpj": self.customer.cpf_cnpj,
                "telephone_number": "11999998888",
                "client_type": Client.ClientType.INDIVIDUAL,
            },
        )
        self.assertEqual(duplicate_response.status_code, 200)
        self.assertFalse(Client.objects.filter(name="Outro Cliente").exists())

        invalid_update = self.client.post(
            reverse("client_update", args=[self.customer.pk]),
            {
                "name": "Maria Silva",
                "cpf_cnpj": VALID_CNPJ_2,
                "telephone_number": self.customer.telephone_number,
                "client_type": Client.ClientType.INDIVIDUAL,
            },
        )
        self.assertEqual(invalid_update.status_code, 200)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.cpf_cnpj, VALID_CPF_1)

    def test_list_view_paginates_clients_and_preserves_search_query(self):
        for i in range(26):
            Client.objects.create(
                name=f"Cliente Lote {i:02d}",
                cpf_cnpj=f"00000000{i:03d}",
                telephone_number="11987654321",
                client_type=Client.ClientType.INDIVIDUAL,
            )

        response = self.client.get(reverse("client_list"), {"q": "Lote"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["is_paginated"])
        self.assertEqual(len(response.context["clients"]), 25)
        self.assertContains(response, "?page=2&amp;q=Lote")

    def test_nonexistent_client_returns_404(self):
        for url_name in ("client_detail", "client_update", "client_delete"):
            response = self.client.get(reverse(url_name, args=[999999]))
            self.assertEqual(response.status_code, 404)
