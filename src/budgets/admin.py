from django.contrib import admin

from budgets.models import Budget, BudgetProduct, Service


class _EditableBudgetInline(admin.TabularInline):
    extra = 1

    def has_add_permission(self, request, obj=None):
        if obj is not None and not obj.is_editable:
            return False
        return super().has_add_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        if obj is not None and not obj.is_editable:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and not obj.is_editable:
            return False
        return super().has_delete_permission(request, obj)


class ServiceInline(_EditableBudgetInline):
    model = Service


class BudgetProductInline(_EditableBudgetInline):
    model = BudgetProduct
    readonly_fields = ("unit_price",)


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("id", "service_provider", "client", "status", "created_at")
    list_filter = ("status", "service_provider")
    search_fields = ("client__name", "client__cpf_cnpj", "service_provider__name")
    readonly_fields = ("created_at", "updated_at")
    inlines = (ServiceInline, BudgetProductInline)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("description", "budget", "service_type", "value", "created_at")
    list_filter = ("service_type",)
    search_fields = ("description",)
    readonly_fields = ("created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        if obj is not None and not obj.budget.is_editable:
            return False
        return super().has_delete_permission(request, obj)


@admin.register(BudgetProduct)
class BudgetProductAdmin(admin.ModelAdmin):
    list_display = ("product", "budget", "quantity", "unit_price", "created_at")
    search_fields = ("product__name", "product__ncm")
    readonly_fields = ("unit_price", "created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        if obj is not None and not obj.budget.is_editable:
            return False
        return super().has_delete_permission(request, obj)