from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from budgets.models import Budget
from catalog.models import Product
from clients.models import Client
from providers.models import ServiceProvider
from providers.test_utils import (
    PROVIDER_CNPJ_1,
    PROVIDER_CNPJ_2,
    PROVIDER_CPF_1,
    create_test_provider,
)

CLIENT_CPF = "11144477735"


class ServiceProviderModelTests(TestCase):
    def test_validates_cpf_and_cnpj_according_to_provider_type(self):
        user = User.objects.create_user(username="u1", password="SenhaSegura#123")

        invalid_pf = ServiceProvider(
            user=user,
            name="Joao Prestador",
            cpf_cnpj=PROVIDER_CNPJ_1,
            email="joao@exemplo.com",
            telephone_number="11988887777",
            provider_type=ServiceProvider.ProviderType.INDIVIDUAL,
        )
        with self.assertRaises(ValidationError) as ctx:
            invalid_pf.full_clean()
        self.assertIn("cpf_cnpj", ctx.exception.message_dict)

        valid_pf = ServiceProvider(
            user=user,
            name="Joao Prestador",
            cpf_cnpj=PROVIDER_CPF_1,
            email="joao@exemplo.com",
            telephone_number="11988887777",
            provider_type=ServiceProvider.ProviderType.INDIVIDUAL,
        )
        valid_pf.full_clean()
        self.assertEqual(valid_pf.document_label, "CPF")
        self.assertEqual(valid_pf.formatted_document, "529.982.247-25")


class ProviderAuthAndIsolationTests(TestCase):
    def test_anonymous_user_is_redirected_to_login(self):
        for url_name in ("core:home", "client_list", "product_list", "budget_list"):
            response = self.client.get(reverse(url_name))
            self.assertRedirects(
                response, f"{reverse('provider_login')}?next={reverse(url_name)}"
            )

    def test_register_creates_user_and_provider_and_logs_in(self):
        response = self.client.post(
            reverse("provider_register"),
            {
                "name": "Oficina Beta LTDA",
                "email": "Contato@Beta.com",
                "cpf_cnpj": "11.222.333/0001-81",
                "telephone_number": "(11) 97777-6666",
                "provider_type": ServiceProvider.ProviderType.LEGAL_ENTITY,
                "password1": "SenhaForte#2026",
                "password2": "SenhaForte#2026",
            },
        )
        self.assertRedirects(response, reverse("core:home"))

        provider = ServiceProvider.objects.get(email="contato@beta.com")
        self.assertEqual(provider.name, "Oficina Beta LTDA")
        self.assertEqual(provider.cpf_cnpj, PROVIDER_CNPJ_1)
        self.assertEqual(provider.telephone_number, "11977776666")

        home_response = self.client.get(reverse("core:home"))
        self.assertContains(home_response, "Oficina Beta LTDA")
        self.assertContains(home_response, "Editar informações")
        self.assertContains(home_response, reverse("provider_update"))

    def test_login_works_with_email_and_username_and_logout_works(self):
        create_test_provider(
            username="alpha_user",
            email="alpha@exemplo.com",
            password="SenhaSegura#123",
        )

        email_login = self.client.post(
            reverse("provider_login"),
            {"username": "ALPHA@EXEMPLO.COM", "password": "SenhaSegura#123"},
        )
        self.assertRedirects(email_login, reverse("core:home"))

        logout_response = self.client.post(reverse("provider_logout"))
        self.assertRedirects(logout_response, reverse("provider_login"))

        username_login = self.client.post(
            reverse("provider_login"),
            {"username": "alpha_user", "password": "SenhaSegura#123"},
        )
        self.assertRedirects(username_login, reverse("core:home"))

    def test_provider_can_edit_own_information_and_syncs_user_email(self):
        user, provider = create_test_provider()
        self.client.force_login(user)

        response = self.client.post(
            reverse("provider_update"),
            {
                "name": "Servicos Alpha Atualizado LTDA",
                "email": "novo@alpha.com",
                "cpf_cnpj": PROVIDER_CNPJ_1,
                "telephone_number": "(11) 95555-4444",
                "provider_type": ServiceProvider.ProviderType.LEGAL_ENTITY,
            },
        )
        self.assertRedirects(response, reverse("core:home"))
        provider.refresh_from_db()
        provider.user.refresh_from_db()
        self.assertEqual(provider.name, "Servicos Alpha Atualizado LTDA")
        self.assertEqual(provider.email, "novo@alpha.com")
        self.assertEqual(provider.user.email, "novo@alpha.com")

    def test_user_without_provider_profile_is_redirected_to_complete_profile(self):
        admin_user = User.objects.create_user(
            username="sem_perfil",
            email="semperfil@exemplo.com",
            password="SenhaSegura#123",
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse("core:home"))
        self.assertRedirects(response, reverse("provider_complete_profile"))

    def test_multi_provider_data_isolation(self):
        user_a, provider_a = create_test_provider(
            username="prov_a",
            email="a@exemplo.com",
            name="Prestador A",
            cpf_cnpj=PROVIDER_CNPJ_1,
        )
        user_b, provider_b = create_test_provider(
            username="prov_b",
            email="b@exemplo.com",
            name="Prestador B",
            cpf_cnpj=PROVIDER_CNPJ_2,
        )

        client_a = Client.objects.create(
            service_provider=provider_a,
            name="Cliente do A",
            email="clientea@exemplo.com",
            cpf_cnpj=CLIENT_CPF,
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        product_a = Product.objects.create(
            service_provider=provider_a,
            name="Produto Exclusivo A",
            price=Decimal("100.00"),
        )
        budget_a = Budget.objects.create(
            service_provider=provider_a,
            client=client_a,
        )

        self.client.force_login(user_b)

        self.assertNotContains(self.client.get(reverse("client_list")), "Cliente do A")
        self.assertNotContains(
            self.client.get(reverse("product_list")), "Produto Exclusivo A"
        )
        self.assertNotContains(self.client.get(reverse("budget_list")), f"#{budget_a.pk}")

        self.assertEqual(
            self.client.get(reverse("client_detail", args=[client_a.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse("product_detail", args=[product_a.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse("budget_detail", args=[budget_a.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse("budget_pdf", args=[budget_a.pk])).status_code,
            404,
        )

        search_response = self.client.get(
            reverse("product_search"), {"q": "Produto Exclusivo A"}
        )
        self.assertEqual(search_response.status_code, 200)
        self.assertEqual(search_response.json()["results"], [])
