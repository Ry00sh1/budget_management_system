from django.contrib import admin

from clients.models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "client_type", "cpf_cnpj", "created_at", "updated_at")
    search_fields = ("name", "cpf_cnpj")
    list_filter = ("client_type",)
    readonly_fields = ("created_at", "updated_at")
