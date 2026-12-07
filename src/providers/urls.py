from django.urls import path

from providers.views import (
    ProviderLoginView,
    ProviderLogoutView,
    ProviderRegisterView,
    ServiceProviderCompleteProfileView,
    ServiceProviderUpdateView,
)

urlpatterns = [
    path("entrar/", ProviderLoginView.as_view(), name="provider_login"),
    path("sair/", ProviderLogoutView.as_view(), name="provider_logout"),
    path("cadastro/", ProviderRegisterView.as_view(), name="provider_register"),
    path(
        "prestador/completar/",
        ServiceProviderCompleteProfileView.as_view(),
        name="provider_complete_profile",
    ),
    path(
        "prestador/editar/",
        ServiceProviderUpdateView.as_view(),
        name="provider_update",
    ),
]
