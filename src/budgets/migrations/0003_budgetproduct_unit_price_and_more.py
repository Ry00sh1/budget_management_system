# Generated manually for safe unit_price backfill and DateTimeField migration

from decimal import Decimal

import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


def backfill_unit_price(apps, schema_editor):
    BudgetProduct = apps.get_model("budgets", "BudgetProduct")
    for item in BudgetProduct.objects.select_related("product").filter(
        unit_price__isnull=True
    ):
        item.unit_price = item.product.price
        item.save(update_fields=["unit_price"])


def normalize_sqlite_dates(apps, schema_editor):
    if schema_editor.connection.vendor != "sqlite":
        return
    with schema_editor.connection.cursor() as cursor:
        for table in ("budgets_budget", "budgets_budgetproduct", "budgets_service"):
            for col in ("created_at", "updated_at"):
                cursor.execute(
                    f"UPDATE {table} SET {col} = {col} || ' 00:00:00' "
                    f"WHERE length({col}) = 10"
                )


class Migration(migrations.Migration):

    dependencies = [
        ("budgets", "0002_alter_budget_status"),
        ("catalog", "0004_alter_product_ncm_alter_product_price"),
        ("clients", "0004_client_created_at_client_updated_at_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="budgetproduct",
            name="unit_price",
            field=models.DecimalField(
                decimal_places=2,
                max_digits=10,
                null=True,
                validators=[
                    django.core.validators.MinValueValidator(Decimal("0.01"))
                ],
            ),
        ),
        migrations.RunPython(backfill_unit_price, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="budgetproduct",
            name="unit_price",
            field=models.DecimalField(
                decimal_places=2,
                max_digits=10,
                validators=[
                    django.core.validators.MinValueValidator(Decimal("0.01"))
                ],
            ),
        ),
        migrations.RemoveField(
            model_name="budget",
            name="product",
        ),
        migrations.AlterField(
            model_name="budget",
            name="client",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, to="clients.client"
            ),
        ),
        migrations.AlterField(
            model_name="budgetproduct",
            name="product",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="budgets",
                to="catalog.product",
            ),
        ),
        migrations.AlterField(
            model_name="budget",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True),
        ),
        migrations.AlterField(
            model_name="budget",
            name="updated_at",
            field=models.DateTimeField(auto_now=True),
        ),
        migrations.AlterField(
            model_name="budgetproduct",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True),
        ),
        migrations.AlterField(
            model_name="budgetproduct",
            name="updated_at",
            field=models.DateTimeField(auto_now=True),
        ),
        migrations.AlterField(
            model_name="service",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True),
        ),
        migrations.AlterField(
            model_name="service",
            name="updated_at",
            field=models.DateTimeField(auto_now=True),
        ),
        migrations.RunPython(normalize_sqlite_dates, migrations.RunPython.noop),
    ]
