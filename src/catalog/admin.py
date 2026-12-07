from django.contrib import admin

from catalog.models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "ncm", "price", "service_provider", "created_at")
    search_fields = ("name", "ncm")
    list_filter = ("service_provider",)
    readonly_fields = ("created_at", "updated_at")
