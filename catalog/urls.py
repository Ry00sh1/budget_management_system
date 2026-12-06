from django.urls import path

from catalog.views import (
    ProductCreateView,
    ProductDeleteView,
    ProductDetailView,
    ProductListView,
    ProductSearchView,
    ProductUpdateView,
)

urlpatterns = [
    path("", ProductListView.as_view(), name="product_list"),
    path("buscar/", ProductSearchView.as_view(), name="product_search"),
    path("novo/", ProductCreateView.as_view(), name="product_create"),
    path("<int:pk>/", ProductDetailView.as_view(), name="product_detail"),
    path("<int:pk>/editar/", ProductUpdateView.as_view(), name="product_update"),
    path("<int:pk>/excluir/", ProductDeleteView.as_view(), name="product_delete"),
]
