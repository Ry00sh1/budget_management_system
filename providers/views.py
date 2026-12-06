from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from providers.forms import (
    ProviderLoginForm,
    ProviderRegistrationForm,
    ServiceProviderForm,
)
from providers.mixins import ProviderRequiredMixin, get_user_provider
from providers.models import ServiceProvider


class ProviderLoginView(LoginView):
    template_name = "providers/login.html"
    authentication_form = ProviderLoginForm
    redirect_authenticated_user = True


class ProviderLogoutView(LogoutView):
    next_page = "provider_login"


class ProviderRegisterView(CreateView):
    model = ServiceProvider
    form_class = ProviderRegistrationForm
    template_name = "providers/register.html"
    success_url = reverse_lazy("core:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("core:home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        provider = form.save()
        self.object = provider
        login(
            self.request,
            provider.user,
            backend="providers.backends.EmailOrUsernameBackend",
        )
        messages.success(
            self.request,
            f"Bem-vindo, {provider.name}! Sua conta foi criada com sucesso.",
        )
        return redirect(self.get_success_url())


class ServiceProviderCompleteProfileView(LoginRequiredMixin, CreateView):
    model = ServiceProvider
    form_class = ServiceProviderForm
    template_name = "providers/provider_form.html"
    success_url = reverse_lazy("core:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and get_user_provider(request.user) is not None:
            return redirect("provider_update")
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        email = getattr(self.request.user, "email", "")
        if email:
            initial["email"] = email
        return initial

    def form_valid(self, form):
        form.instance.user = self.request.user
        response = super().form_valid(form)
        messages.success(
            self.request, "Perfil do prestador de serviços cadastrado com sucesso."
        )
        return response


class ServiceProviderUpdateView(ProviderRequiredMixin, UpdateView):
    model = ServiceProvider
    form_class = ServiceProviderForm
    template_name = "providers/provider_form.html"
    success_url = reverse_lazy("core:home")

    def get_object(self, queryset=None) -> ServiceProvider:
        return self.provider

    def form_valid(self, form):
        messages.success(
            self.request, "Informações do prestador de serviços atualizadas com sucesso."
        )
        return super().form_valid(form)
