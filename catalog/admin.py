from django.contrib import admin

from catalog.models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "ncm", "price", "created_at", "updated_at")
    search_fields = ("name", "ncm")
    readonly_fields = ("created_at", "updated_at")
