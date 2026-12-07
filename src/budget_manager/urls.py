from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("", include("core.urls")),
    path("", include("providers.urls")),
    path("admin/", admin.site.urls),
    path("clientes/", include("clients.urls")),
    path("produtos/", include("catalog.urls")),
    path("orcamentos/", include("budgets.urls")),
]
