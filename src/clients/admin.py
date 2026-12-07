from django.contrib import admin

from clients.models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "client_type",
        "cpf_cnpj",
        "service_provider",
        "created_at",
    )
    search_fields = ("name", "email", "cpf_cnpj")
    list_filter = ("client_type", "service_provider")
    readonly_fields = ("created_at", "updated_at")
