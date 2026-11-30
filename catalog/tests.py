from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from catalog.models import Product


class ProductModelTests(TestCase):
    def test_str_returns_product_name(self):
        product = Product(name="Notebook", price=Decimal("2500.00"), ncm="84713012")

        self.assertEqual(str(product), "Notebook")

    def test_created_and_updated_at_are_set_on_create(self):
        product = Product.objects.create(
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )

        self.assertIsNotNone(product.created_at)
        self.assertIsNotNone(product.updated_at)

    def test_price_cannot_be_zero(self):
        product = Product(name="Notebook", price=Decimal("0.00"), ncm="84713012")

        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_price_cannot_be_negative(self):
        product = Product(name="Notebook", price=Decimal("-1.00"), ncm="84713012")

        with self.assertRaises(ValidationError):
            product.full_clean()


class ProductViewTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )

    def test_list_view_renders_and_filters_by_name_or_ncm(self):
        Product.objects.create(
            name="Mouse sem fio",
            price=Decimal("120.00"),
            ncm="84716053",
        )

        response = self.client.get(reverse("product_list"), {"q": "84716053"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mouse sem fio")
        self.assertNotContains(response, "Notebook")

    def test_create_product_valid_and_rejects_zero_price(self):
        invalid_response = self.client.post(
            reverse("product_create"),
            {"name": "Cabo HDMI", "price": "0.00", "ncm": "85444200"},
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertFalse(Product.objects.filter(name="Cabo HDMI").exists())

        valid_response = self.client.post(
            reverse("product_create"),
            {"name": "Cabo HDMI", "price": "45.50", "ncm": "85444200"},
        )
        self.assertRedirects(valid_response, reverse("product_list"))
        self.assertTrue(Product.objects.filter(name="Cabo HDMI").exists())

    def test_detail_update_and_delete_product(self):
        detail_response = self.client.get(
            reverse("product_detail", args=[self.product.pk])
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "84713012")

        update_response = self.client.post(
            reverse("product_update", args=[self.product.pk]),
            {"name": "Notebook Pro", "price": "3200.00", "ncm": "84713012"},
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
