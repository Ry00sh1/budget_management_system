import django.db.models.deletion
from django.db import migrations, models


def backfill_budgets_and_statuses(apps, schema_editor):
    Budget = apps.get_model("budgets", "Budget")
    for budget in Budget.objects.select_related("client").all():
        updated_fields = []
        if budget.service_provider_id is None and budget.client_id is not None:
            budget.service_provider_id = budget.client.service_provider_id
            updated_fields.append("service_provider")
        if budget.status == "CONFIRMED":
            budget.status = "NF_CONFIRMED"
            updated_fields.append("status")
        if updated_fields:
            budget.save(update_fields=updated_fields)


class Migration(migrations.Migration):

    dependencies = [
        ("budgets", "0003_budgetproduct_unit_price_and_more"),
        ("catalog", "0006_product_service_provider"),
        ("clients", "0006_client_email_client_service_provider_and_more"),
        ("providers", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="budget",
            name="service_provider",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="budgets",
                to="providers.serviceprovider",
            ),
        ),
        migrations.AlterField(
            model_name="budget",
            name="status",
            field=models.CharField(
                choices=[
                    ("DRAFT", "Rascunho"),
                    ("SENT", "Enviado"),
                    ("NF_CONFIRMED", "Emissão de NF Confirmada"),
                    ("NF_ISSUED", "NF Emitida"),
                    ("CANCELLED", "Cancelado"),
                ],
                default="DRAFT",
                max_length=20,
            ),
        ),
        migrations.RunPython(backfill_budgets_and_statuses, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="budget",
            name="service_provider",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="budgets",
                to="providers.serviceprovider",
            ),
        ),
    ]
