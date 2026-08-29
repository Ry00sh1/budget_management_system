from django.test import TestCase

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
