from django.urls import path
from clients.views import (
    ClientListView,
    ClientCreateView,
    ClientDetailView,
    ClientUpdateView,
    ClientDeleteView,
)

urlpatterns = [
    path("", ClientListView.as_view(), name="client_list"),
    path("novo/", ClientCreateView.as_view(), name="client_create"),
    path("<int:pk>/", ClientDetailView.as_view(), name="client_detail"),
    path("<int:pk>/editar/", ClientUpdateView.as_view(), name="client_update"),
    path("<int:pk>/excluir/", ClientDeleteView.as_view(), name="client_delete"),
]
