from django.contrib import messages
from django.db.models import ProtectedError, Q
from django.http import QueryDict
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from clients.forms import ClientForm
from clients.models import Client
from providers.mixins import ProviderRequiredMixin


class ClientListView(ProviderRequiredMixin, ListView):
    model = Client
    template_name = "clients/client_list.html"
    context_object_name = "clients"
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
            digits = "".join(c for c in search if c.isdigit())
            query = (
                Q(name__icontains=search)
                | Q(email__icontains=search)
                | Q(cpf_cnpj__icontains=search)
            )
            if digits:
                query |= Q(cpf_cnpj__icontains=digits)
            qs = qs.filter(query)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = QueryDict(mutable=True)
        search = self.request.GET.get("q", "").strip()
        if search:
            params["q"] = search
        context["pagination_query"] = params.urlencode()
        return context


class ClientCreateView(ProviderRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = "clients/client_form.html"
    success_url = reverse_lazy("client_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["service_provider"] = self.provider
        return kwargs

    def form_valid(self, form):
        form.instance.service_provider = self.provider
        messages.success(self.request, "Cliente cadastrado com sucesso.")
        return super().form_valid(form)


class ClientUpdateView(ProviderRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = "clients/client_form.html"
    success_url = reverse_lazy("client_list")

    def get_queryset(self):
        return super().get_queryset().filter(service_provider=self.provider)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["service_provider"] = self.provider
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Cliente atualizado com sucesso.")
        return super().form_valid(form)


class ClientDetailView(ProviderRequiredMixin, DetailView):
    model = Client
    template_name = "clients/client_detail.html"
    context_object_name = "client"

    def get_queryset(self):
        return super().get_queryset().filter(service_provider=self.provider)


class ClientDeleteView(ProviderRequiredMixin, DeleteView):
    model = Client
    template_name = "clients/client_confirm_delete.html"
    context_object_name = "client"
    success_url = reverse_lazy("client_list")

    def get_queryset(self):
        return super().get_queryset().filter(service_provider=self.provider)

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "Não é possível excluir este cliente porque existem orçamentos vinculados a ele.",
            )
            return redirect("client_detail", pk=self.object.pk)
        messages.success(self.request, "Cliente excluído com sucesso.")
        return response
