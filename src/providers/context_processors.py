from providers.mixins import get_user_provider


def active_service_provider(request):
    return {
        "active_provider": get_user_provider(request.user),
    }
