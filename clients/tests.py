from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from clients.models import Client


class ClientModelTests(TestCase):
    def test_str_returns_client_name(self):
        client = Client(
            name="Maria Silva",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )

        self.assertEqual(str(client), "Maria Silva")

    def test_created_and_updated_at_are_set_on_create(self):
        client = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )

        self.assertIsNotNone(client.created_at)
        self.assertIsNotNone(client.updated_at)

    def test_individual_client_requires_valid_cpf(self):
        client = Client(
            name="Maria Silva",
            cpf_cnpj="12345678000199",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )

        with self.assertRaises(ValidationError) as context:
            client.full_clean()

        self.assertIn("cpf_cnpj", context.exception.message_dict)
        self.assertIn(
            "Pessoa Física deve informar um CPF válido.",
            context.exception.message_dict["cpf_cnpj"],
        )

    def test_legal_entity_client_requires_valid_cnpj(self):
        client = Client(
            name="Empresa Exemplo LTDA",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.LEGAL_ENTITY,
        )

        with self.assertRaises(ValidationError) as context:
            client.full_clean()

        self.assertIn("cpf_cnpj", context.exception.message_dict)
        self.assertIn(
            "Pessoa Jurídica deve informar um CNPJ válido.",
            context.exception.message_dict["cpf_cnpj"],
        )


class ClientViewTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj="12345678901",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )

    def test_list_view_renders_and_filters_by_query(self):
        Client.objects.create(
            name="Empresa Norte LTDA",
            cpf_cnpj="12345678000199",
            telephone_number="1133334444",
            client_type=Client.ClientType.LEGAL_ENTITY,
        )

        response = self.client.get(reverse("client_list"), {"q": "Norte"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Empresa Norte LTDA")
        self.assertNotContains(response, "Maria Silva")

    def test_create_client_via_post(self):
        response = self.client.post(
            reverse("client_create"),
            {
                "name": "Carlos Pereira",
                "cpf_cnpj": "98765432100",
                "telephone_number": "11912345678",
                "client_type": Client.ClientType.INDIVIDUAL,
            },
        )
        self.assertRedirects(response, reverse("client_list"))
        self.assertTrue(Client.objects.filter(cpf_cnpj="98765432100").exists())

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
