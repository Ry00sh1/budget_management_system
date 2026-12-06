from django.db.models import Count, Q
from django.views.generic import TemplateView

from budgets.models import Budget
from catalog.models import Product
from clients.models import Client


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        budget_counts = Budget.objects.aggregate(
            total=Count("id"),
            draft=Count("id", filter=Q(status=Budget.Status.DRAFT)),
            confirmed=Count("id", filter=Q(status=Budget.Status.CONFIRMED)),
        )
        context["clients_count"] = Client.objects.count()
        context["products_count"] = Product.objects.count()
        context["draft_budgets_count"] = budget_counts["draft"]
        context["confirmed_budgets_count"] = budget_counts["confirmed"]
        context["total_budgets_count"] = budget_counts["total"]
        context["recent_budgets"] = (
            Budget.objects.select_related("client")
            .prefetch_related("services", "products__product")
            .order_by("-id")[:5]
        )
        return context
