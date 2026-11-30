from django.core.exceptions import ValidationError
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
