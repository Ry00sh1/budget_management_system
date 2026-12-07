from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import redirect

from providers.models import ServiceProvider


def get_user_provider(user) -> ServiceProvider | None:
    if not getattr(user, "is_authenticated", False):
        return None
    try:
        return user.service_provider
    except ObjectDoesNotExist:
        return None


class ProviderRequiredMixin(LoginRequiredMixin):
    provider: ServiceProvider

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        provider = get_user_provider(request.user)
        if provider is None:
            messages.warning(
                request,
                "Complete os dados do seu perfil de Prestador de Serviços para continuar.",
            )
            return redirect("provider_complete_profile")

        self.provider = provider
        return super().dispatch(request, *args, **kwargs)
