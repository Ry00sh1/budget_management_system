import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def _get_or_create_default_provider(apps):
    ServiceProvider = apps.get_model("providers", "ServiceProvider")
    provider = ServiceProvider.objects.order_by("pk").first()
    if provider is not None:
        return provider

    app_label, model_name = settings.AUTH_USER_MODEL.split(".")
    User = apps.get_model(app_label, model_name)
    user = User.objects.order_by("pk").first()
    if user is None:
        user = User.objects.create(
            username="prestador-padrao",
            email="prestador@exemplo.com",
            is_active=True,
        )

    email = (getattr(user, "email", "") or "prestador@exemplo.com").strip().lower()
    return ServiceProvider.objects.create(
        user=user,
        name=getattr(user, "username", "Prestador Padrão"),
        cpf_cnpj="11222333000181",
        email=email,
        telephone_number="11999999999",
        provider_type="Legal Entity",
    )


def backfill_products(apps, schema_editor):
    Product = apps.get_model("catalog", "Product")
    if not Product.objects.filter(service_provider__isnull=True).exists():
        return

    provider = _get_or_create_default_provider(apps)
    Product.objects.filter(service_provider__isnull=True).update(
        service_provider=provider
    )


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0005_alter_product_created_at_alter_product_updated_at"),
        ("providers", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="product",
            name="service_provider",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="products",
                to="providers.serviceprovider",
            ),
        ),
        migrations.RunPython(backfill_products, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="product",
            name="service_provider",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="products",
                to="providers.serviceprovider",
            ),
        ),
    ]
