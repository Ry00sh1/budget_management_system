from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from budgets.models import Budget, BudgetProduct
from catalog.forms import ProductForm
from catalog.models import Product
from clients.models import Client
from providers.test_utils import create_test_provider


class ProductModelTests(TestCase):
    def setUp(self):
        _, self.provider = create_test_provider()

    def test_str_returns_product_name(self):
        product = Product(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )

        self.assertEqual(str(product), "Notebook")

    def test_created_and_updated_at_are_timezone_aware_datetimes(self):
        product = Product.objects.create(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )

        self.assertTrue(timezone.is_aware(product.created_at))
        self.assertTrue(timezone.is_aware(product.updated_at))

    def test_price_cannot_be_zero(self):
        product = Product(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("0.00"),
            ncm="84713012",
        )

        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_price_cannot_be_negative(self):
        product = Product(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("-1.00"),
            ncm="84713012",
        )

        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_ncm_is_optional(self):
        product = Product(
            service_provider=self.provider,
            name="Servico avulso",
            price=Decimal("50.00"),
            ncm="",
        )

        product.full_clean()
        product.save()
        self.assertEqual(product.ncm, "")

    def test_ncm_must_have_exact_eight_digits_when_provided(self):
        for invalid_ncm in ("1234567", "123456789", "8471a012", "8471.301"):
            product = Product(
                service_provider=self.provider,
                name="Notebook",
                price=Decimal("2500.00"),
                ncm=invalid_ncm,
            )
            with self.assertRaises(ValidationError) as context:
                product.full_clean()
            self.assertIn("ncm", context.exception.message_dict)


class ProductFormTests(TestCase):
    def setUp(self):
        _, self.provider = create_test_provider()

    def test_accepts_all_valid_currency_formats_and_optional_ncm(self):
        cases = (
            ("1.250,90", Decimal("1250.90")),
            ("R$ 1.250,90", Decimal("1250.90")),
            ("45,9", Decimal("45.90")),
            ("45.90", Decimal("45.90")),
            ("1.250", Decimal("1250")),
            ("100", Decimal("100")),
        )
        for raw_price, expected in cases:
            with self.subTest(raw_price=raw_price):
                form = ProductForm(
                    data={
                        "name": "  Monitor 27 polegadas  ",
                        "price": raw_price,
                        "ncm": "",
                    }
                )
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["name"], "Monitor 27 polegadas")
                self.assertEqual(form.cleaned_data["price"], expected)

    def test_rejects_invalid_ncm_blank_name_and_invalid_price_values(self):
        form = ProductForm(
            data={
                "name": "   ",
                "price": "0,00",
                "ncm": "12345",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)
        self.assertIn("price", form.errors)
        self.assertIn("ncm", form.errors)

        for bad_price in ("abc", "999.999.999,99", "12,345"):
            with self.subTest(bad_price=bad_price):
                bad_price_form = ProductForm(
                    data={
                        "name": "Teclado",
                        "price": bad_price,
                        "ncm": "84716052",
                    }
                )
                self.assertFalse(bad_price_form.is_valid())
                self.assertIn("price", bad_price_form.errors)

    def test_initial_instance_renders_price_with_brl_decimals(self):
        product = Product.objects.create(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.50"),
            ncm="84713012",
        )
        form = ProductForm(instance=product)

        self.assertEqual(form["price"].value(), "2.500,50")


class ProductViewTests(TestCase):
    def setUp(self):
        self.user, self.provider = create_test_provider()
        self.client.force_login(self.user)
        self.product = Product.objects.create(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )

    def test_list_view_renders_and_filters_by_name_or_ncm(self):
        Product.objects.create(
            service_provider=self.provider,
            name="Mouse sem fio",
            price=Decimal("120.00"),
            ncm="84716053",
        )

        response = self.client.get(reverse("product_list"), {"q": "84716053"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mouse sem fio")
        self.assertNotContains(response, "Notebook")

    def test_product_search_endpoint_orders_by_closest_match(self):
        Product.objects.create(
            service_provider=self.provider,
            name="Cabo HDMI",
            price=Decimal("45.00"),
        )
        Product.objects.create(
            service_provider=self.provider,
            name="Adaptador Cabo USB",
            price=Decimal("30.00"),
        )
        Product.objects.create(
            service_provider=self.provider,
            name="Cabo",
            price=Decimal("15.00"),
        )

        response = self.client.get(reverse("product_search"), {"q": "Cabo"})
        self.assertEqual(response.status_code, 200)
        names = [item["name"] for item in response.json()["results"]]
        self.assertEqual(names, ["Cabo", "Cabo HDMI", "Adaptador Cabo USB"])

    def test_create_product_valid_and_rejects_zero_price_or_invalid_ncm(self):
        invalid_response = self.client.post(
            reverse("product_create"),
            {"name": "Cabo HDMI", "price": "0,00", "ncm": "85444200"},
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertFalse(Product.objects.filter(name="Cabo HDMI").exists())

        invalid_ncm_response = self.client.post(
            reverse("product_create"),
            {"name": "Cabo HDMI", "price": "45,50", "ncm": "8544"},
        )
        self.assertEqual(invalid_ncm_response.status_code, 200)
        self.assertFalse(Product.objects.filter(name="Cabo HDMI").exists())

        valid_without_ncm = self.client.post(
            reverse("product_create"),
            {"name": "Cabo HDMI", "price": "1.045,50", "ncm": ""},
        )
        self.assertRedirects(valid_without_ncm, reverse("product_list"))
        created = Product.objects.get(name="Cabo HDMI")
        self.assertEqual(created.price, Decimal("1045.50"))
        self.assertEqual(created.ncm, "")
        self.assertEqual(created.service_provider, self.provider)

        detail_without_ncm = self.client.get(
            reverse("product_detail", args=[created.pk])
        )
        self.assertEqual(detail_without_ncm.status_code, 200)
        self.assertContains(detail_without_ncm, "—")

    def test_detail_update_and_delete_product(self):
        detail_response = self.client.get(
            reverse("product_detail", args=[self.product.pk])
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "84713012")

        update_response = self.client.post(
            reverse("product_update", args=[self.product.pk]),
            {"name": "Notebook Pro", "price": "3.200,00", "ncm": "84713012"},
        )
        self.assertRedirects(update_response, reverse("product_list"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, "Notebook Pro")
        self.assertEqual(self.product.price, Decimal("3200.00"))

        delete_response = self.client.post(
            reverse("product_delete", args=[self.product.pk])
        )
        self.assertRedirects(delete_response, reverse("product_list"))
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())

    def test_delete_product_linked_to_budget_is_blocked_by_protect(self):
        customer = Client.objects.create(
            service_provider=self.provider,
            name="Maria Silva",
            email="maria@exemplo.com",
            cpf_cnpj="52998224725",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        budget = Budget.objects.create(
            service_provider=self.provider,
            client=customer,
            status=Budget.Status.NF_ISSUED,
        )
        BudgetProduct.objects.create(budget=budget, product=self.product, quantity=2)

        response = self.client.post(reverse("product_delete", args=[self.product.pk]))
        self.assertRedirects(response, reverse("product_detail", args=[self.product.pk]))
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
        self.assertEqual(budget.products.count(), 1)

    def test_list_view_paginates_products_and_preserves_search_query(self):
        for i in range(26):
            Product.objects.create(
                service_provider=self.provider,
                name=f"Item Lote {i:02d}",
                price=Decimal("10.00"),
                ncm="",
            )

        response = self.client.get(reverse("product_list"), {"q": "Lote"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["is_paginated"])
        self.assertEqual(len(response.context["products"]), 25)
        self.assertContains(response, "?page=2&amp;q=Lote")

    def test_search_by_name_rejects_invalid_price_on_update_and_returns_404(self):
        Product.objects.create(
            service_provider=self.provider,
            name="Mouse sem fio",
            price=Decimal("120.00"),
            ncm="84716053",
        )

        name_response = self.client.get(reverse("product_list"), {"q": "Mouse"})
        self.assertEqual(name_response.status_code, 200)
        self.assertContains(name_response, "Mouse sem fio")
        self.assertNotContains(name_response, "Notebook")

        invalid_update = self.client.post(
            reverse("product_update", args=[self.product.pk]),
            {"name": "Notebook", "price": "-10,00", "ncm": "84713012"},
        )
        self.assertEqual(invalid_update.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, Decimal("2500.00"))

        for url_name in ("product_detail", "product_update", "product_delete"):
            response = self.client.get(reverse(url_name, args=[999999]))
            self.assertEqual(response.status_code, 404)
