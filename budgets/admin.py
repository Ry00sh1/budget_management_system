from django.contrib import admin
from budgets.models import Service, BudgetProduct, Budget

admin.site.register(Service)
admin.site.register(BudgetProduct)
admin.site.register(Budget)