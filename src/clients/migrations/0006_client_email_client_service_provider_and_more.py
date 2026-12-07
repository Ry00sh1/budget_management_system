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


def backfill_clients(apps, schema_editor):
    Client = apps.get_model("clients", "Client")
    if not Client.objects.exists():
        return

    provider = _get_or_create_default_provider(apps)
    for client in Client.objects.all():
        updated_fields = []
        if client.service_provider_id is None:
            client.service_provider = provider
            updated_fields.append("service_provider")
        if not client.email:
            client.email = f"cliente-{client.pk}@atualizar.invalid"
            updated_fields.append("email")
        if updated_fields:
            client.save(update_fields=updated_fields)


class Migration(migrations.Migration):

    dependencies = [
        ("clients", "0005_alter_client_cpf_cnpj_alter_client_created_at_and_more"),
        ("providers", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="client",
            name="email",
            field=models.EmailField(default="", max_length=254),
        ),
        migrations.AddField(
            model_name="client",
            name="service_provider",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="clients",
                to="providers.serviceprovider",
            ),
        ),
        migrations.RunPython(backfill_clients, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="client",
            name="email",
            field=models.EmailField(max_length=254),
        ),
        migrations.AlterField(
            model_name="client",
            name="service_provider",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="clients",
                to="providers.serviceprovider",
            ),
        ),
        migrations.AlterField(
            model_name="client",
            name="cpf_cnpj",
            field=models.CharField(max_length=18),
        ),
        migrations.AddConstraint(
            model_name="client",
            constraint=models.UniqueConstraint(
                fields=("service_provider", "cpf_cnpj"),
                name="unique_client_cpf_cnpj_per_provider",
            ),
        ),
    ]
