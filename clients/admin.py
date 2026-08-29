from django.contrib import admin


class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "client_type", "created_at", "updated_at")
    readonly_fields = ("created_at", "updated_at")
