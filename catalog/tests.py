from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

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
