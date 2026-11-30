from django.views.generic import TemplateView

from budgets.models import Budget
from catalog.models import Product
from clients.models import Client


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["clients_count"] = Client.objects.count()
        context["products_count"] = Product.objects.count()
        context["draft_budgets_count"] = Budget.objects.filter(
            status=Budget.Status.DRAFT
        ).count()
        context["confirmed_budgets_count"] = Budget.objects.filter(
            status=Budget.Status.CONFIRMED
        ).count()
        context["total_budgets_count"] = Budget.objects.count()
        context["recent_budgets"] = (
            Budget.objects.select_related("client").order_by("-id")[:5]
        )
        return context
