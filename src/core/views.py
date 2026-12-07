from django.db.models import Count, Q
from django.views.generic import TemplateView

from budgets.models import Budget
from catalog.models import Product
from clients.models import Client
from providers.mixins import ProviderRequiredMixin


class HomeView(ProviderRequiredMixin, TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        provider_budgets = Budget.objects.filter(service_provider=self.provider)
        budget_counts = provider_budgets.aggregate(
            total=Count("id"),
            draft=Count("id", filter=Q(status=Budget.Status.DRAFT)),
            sent=Count("id", filter=Q(status=Budget.Status.SENT)),
            nf_confirmed=Count("id", filter=Q(status=Budget.Status.NF_CONFIRMED)),
            nf_issued=Count("id", filter=Q(status=Budget.Status.NF_ISSUED)),
        )
        context["clients_count"] = Client.objects.filter(
            service_provider=self.provider
        ).count()
        context["products_count"] = Product.objects.filter(
            service_provider=self.provider
        ).count()
        context["draft_budgets_count"] = budget_counts["draft"]
        context["sent_budgets_count"] = budget_counts["sent"]
        context["nf_confirmed_budgets_count"] = budget_counts["nf_confirmed"]
        context["nf_issued_budgets_count"] = budget_counts["nf_issued"]
        context["total_budgets_count"] = budget_counts["total"]
        context["recent_budgets"] = (
            provider_budgets.select_related("client")
            .prefetch_related("services", "products__product")
            .order_by("-id")[:5]
        )
        return context
