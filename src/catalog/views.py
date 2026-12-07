from django.contrib import messages
from django.db.models import Case, IntegerField, ProtectedError, Q, Value, When
from django.http import JsonResponse, QueryDict
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from catalog.forms import ProductForm
from catalog.models import Product
from common.validators import format_brl_decimal
from providers.mixins import ProviderRequiredMixin


class ProductListView(ProviderRequiredMixin, ListView):
    model = Product
    template_name = "catalog/product_list.html"
    context_object_name = "products"
    paginate_by = 25

    def get_queryset(self):
        qs = (
            super()
            .get_queryset()
            .filter(service_provider=self.provider)
            .order_by("name")
        )
        search = self.request.GET.get("q", "").strip()
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(ncm__icontains=search))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = QueryDict(mutable=True)
        search = self.request.GET.get("q", "").strip()
        if search:
            params["q"] = search
        context["pagination_query"] = params.urlencode()
        return context


class ProductSearchView(ProviderRequiredMixin, View):
    http_method_names = ["get"]

    def get(self, request) -> JsonResponse:
        query = request.GET.get("q", "").strip()
        qs = Product.objects.filter(service_provider=self.provider)

        if query:
            qs = (
                qs.filter(Q(name__icontains=query) | Q(ncm__icontains=query))
                .annotate(
                    match_rank=Case(
                        When(name__iexact=query, then=Value(0)),
                        When(name__istartswith=query, then=Value(1)),
                        When(name__icontains=query, then=Value(2)),
                        default=Value(3),
                        output_field=IntegerField(),
                    )
                )
                .order_by("match_rank", "name")
            )
        else:
            qs = qs.order_by("name")

        results = [
            {
                "id": product.pk,
                "name": product.name,
                "price_display": f"R$ {format_brl_decimal(product.price)}",
            }
            for product in qs[:12]
        ]
        return JsonResponse({"results": results})


class ProductCreateView(ProviderRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = "catalog/product_form.html"
    success_url = reverse_lazy("product_list")

    def form_valid(self, form):
        form.instance.service_provider = self.provider
        messages.success(self.request, "Produto cadastrado com sucesso.")
        return super().form_valid(form)


class ProductDetailView(ProviderRequiredMixin, DetailView):
    model = Product
    template_name = "catalog/product_detail.html"
    context_object_name = "product"

    def get_queryset(self):
        return super().get_queryset().filter(service_provider=self.provider)


class ProductUpdateView(ProviderRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = "catalog/product_form.html"
    success_url = reverse_lazy("product_list")

    def get_queryset(self):
        return super().get_queryset().filter(service_provider=self.provider)

    def form_valid(self, form):
        messages.success(self.request, "Produto atualizado com sucesso.")
        return super().form_valid(form)


class ProductDeleteView(ProviderRequiredMixin, DeleteView):
    model = Product
    template_name = "catalog/product_confirm_delete.html"
    context_object_name = "product"
    success_url = reverse_lazy("product_list")

    def get_queryset(self):
        return super().get_queryset().filter(service_provider=self.provider)

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "Não é possível excluir este produto porque ele está vinculado a um ou mais orçamentos.",
            )
            return redirect("product_detail", pk=self.object.pk)
        messages.success(self.request, "Produto excluído com sucesso.")
        return response
