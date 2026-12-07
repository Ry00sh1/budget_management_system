from django.contrib import admin

from providers.models import ServiceProvider


@admin.register(ServiceProvider)
class ServiceProviderAdmin(admin.ModelAdmin):
    list_display = ("name", "provider_type", "cpf_cnpj", "email", "created_at")
    search_fields = ("name", "cpf_cnpj", "email")
    list_filter = ("provider_type",)
    readonly_fields = ("created_at", "updated_at")
