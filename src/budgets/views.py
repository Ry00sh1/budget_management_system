from typing import Any

from django.contrib import messages
from django.db import transaction
from django.db.models import QuerySet
from django.http import Http404, HttpResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from budgets.domain import (
    BudgetDomainError,
    BudgetNotFoundError,
    build_next_status_actions,
    build_pipeline_steps,
)
from budgets.forms import BudgetForm, BudgetProductFormSet, ServiceFormSet
from budgets.models import Budget
from budgets.services import (
    build_change_budget_status_use_case,
    build_generate_budget_pdf_use_case,
)
from budgets.use_cases import (
    ChangeBudgetStatusRequest,
    GenerateBudgetPdfRequest,
)
from clients.models import Client
from providers.mixins import ProviderRequiredMixin


class BudgetFormsetMixin:
    def get_form_kwargs(self) -> dict[str, Any]:
        kwargs = super().get_form_kwargs()  # type: ignore[misc]
        kwargs["service_provider"] = self.provider  # type: ignore[attr-defined]
        return kwargs

    def _build_formsets(self, data=None, instance: Budget | None = None):
        return (
            ServiceFormSet(data, instance=instance, prefix="services"),
            BudgetProductFormSet(
                data,
                instance=instance,
                prefix="products",
                form_kwargs={"service_provider": self.provider},  # type: ignore[attr-defined]
            ),
        )

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)  # type: ignore[misc]
        if (
            "service_formset" not in context
            or "budgetproduct_formset" not in context
        ):
            service_formset, budgetproduct_formset = self._build_formsets(
                instance=getattr(self, "object", None)
            )
            context.setdefault("service_formset", service_formset)
            context.setdefault("budgetproduct_formset", budgetproduct_formset)
        return context

    def _save_budget_and_formsets(
        self, form, service_formset, budgetproduct_formset
    ) -> Budget:
        form.instance.service_provider = self.provider  # type: ignore[attr-defined]
        budget = form.save()
        self.object = budget
        service_formset.instance = budget
        service_formset.save()
        budgetproduct_formset.instance = budget
        budgetproduct_formset.save()
        return budget


class BudgetCreateView(ProviderRequiredMixin, BudgetFormsetMixin, CreateView):
    model = Budget
    form_class = BudgetForm
    template_name = "budgets/budget_form.html"

    def get_initial(self) -> dict[str, Any]:
        initial = super().get_initial()
        client_id = self.request.GET.get("client")
        if client_id and client_id.isdigit():
            if Client.objects.filter(
                pk=int(client_id), service_provider=self.provider
            ).exists():
                initial["client"] = int(client_id)
        return initial

    def post(self, request, *args, **kwargs):
        self.object = None

        form = self.get_form()
        service_formset, budgetproduct_formset = self._build_formsets(request.POST)

        if (
            form.is_valid()
            and service_formset.is_valid()
            and budgetproduct_formset.is_valid()
        ):
            with transaction.atomic():
                budget = self._save_budget_and_formsets(
                    form, service_formset, budgetproduct_formset
                )

            messages.success(request, f"Orçamento #{budget.pk} criado com sucesso.")
            return redirect("budget_detail", pk=budget.pk)

        return self.render_to_response(
            self.get_context_data(
                form=form,
                service_formset=service_formset,
                budgetproduct_formset=budgetproduct_formset,
            )
        )


class BudgetListView(ProviderRequiredMixin, ListView):
    model = Budget
    template_name = "budgets/budget_list.html"
    context_object_name = "budgets"

    def _get_valid_status(self) -> str:
        status = self.request.GET.get("status", "")
        return status if status in Budget.Status.values else ""

    def get_queryset(self) -> QuerySet[Budget]:
        qs = (
            super()
            .get_queryset()
            .filter(service_provider=self.provider)
            .select_related("client")
            .prefetch_related("services", "products__product")
            .order_by("-id")
        )
        status = self._get_valid_status()
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        current_status = self._get_valid_status()
        context["status_choices"] = Budget.Status.choices
        context["current_status"] = current_status

        params = QueryDict(mutable=True)
        if current_status:
            params["status"] = current_status
        paginate_param = self.request.GET.get("paginate")
        if paginate_param:
            params["paginate"] = str(self.get_paginate_by(self.object_list))
        context["pagination_query"] = params.urlencode()
        return context

    def get_paginate_by(self, queryset: Any) -> int:
        value = self.request.GET.get("paginate", "10")
        try:
            page_size = int(value)
        except ValueError:
            page_size = 10

        return max(1, min(page_size, 100))


class BudgetDetailView(ProviderRequiredMixin, DetailView):
    model = Budget
    template_name = "budgets/budget_detail.html"
    context_object_name = "budget"

    def get_queryset(self) -> QuerySet[Budget]:
        return (
            super()
            .get_queryset()
            .filter(service_provider=self.provider)
            .select_related("client", "service_provider")
            .prefetch_related("services", "products__product")
        )

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        budget: Budget = self.object
        context["next_status_actions"] = build_next_status_actions(budget.status)
        context["pipeline_steps"] = build_pipeline_steps(budget.status)
        return context


class BudgetUpdateView(ProviderRequiredMixin, BudgetFormsetMixin, UpdateView):
    model = Budget
    form_class = BudgetForm
    template_name = "budgets/budget_form.html"

    def get_queryset(self) -> QuerySet[Budget]:
        return super().get_queryset().filter(service_provider=self.provider)

    def get_success_url(self) -> str:
        return reverse("budget_detail", kwargs={"pk": self.object.pk})

    def _redirect_if_not_editable(self, request):
        if not self.object.is_editable:
            messages.warning(
                request,
                (
                    f"Orçamentos com status {self.object.get_status_display()} "
                    "não podem ser editados."
                ),
            )
            return redirect("budget_detail", pk=self.object.pk)
        return None

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        blocked_response = self._redirect_if_not_editable(request)
        if blocked_response is not None:
            return blocked_response
        return self.render_to_response(self.get_context_data())

    def post(self, request, *args, **kwargs):
        with transaction.atomic():
            # shortcut: select_for_update() is a no-op on SQLite; locks rows on PostgreSQL/MySQL
            self.object = get_object_or_404(
                Budget.objects.select_for_update().filter(
                    service_provider=self.provider
                ),
                pk=self.kwargs["pk"],
            )
            blocked_response = self._redirect_if_not_editable(request)
            if blocked_response is not None:
                return blocked_response

            form = self.get_form()
            service_formset, budgetproduct_formset = self._build_formsets(
                request.POST, instance=self.object
            )

            if (
                form.is_valid()
                and service_formset.is_valid()
                and budgetproduct_formset.is_valid()
            ):
                budget = self._save_budget_and_formsets(
                    form, service_formset, budgetproduct_formset
                )
                messages.success(
                    request, f"Orçamento #{budget.pk} atualizado com sucesso."
                )
                return redirect(self.get_success_url())

        return self.render_to_response(
            self.get_context_data(
                form=form,
                service_formset=service_formset,
                budgetproduct_formset=budgetproduct_formset,
            )
        )


class BudgetStatusUpdateView(ProviderRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk: int) -> HttpResponse:
        use_case = build_change_budget_status_use_case()
        try:
            result = use_case.execute(
                ChangeBudgetStatusRequest(
                    budget_id=pk,
                    provider_id=self.provider.pk,
                    new_status=request.POST.get("status", ""),
                )
            )
        except BudgetNotFoundError as exc:
            raise Http404(str(exc)) from exc
        except BudgetDomainError as exc:
            messages.error(request, str(exc))
            return redirect("budget_detail", pk=pk)

        messages.success(
            request,
            (
                f"Status do orçamento #{result.budget_id} atualizado para "
                f"{result.status_label}."
            ),
        )
        return redirect("budget_detail", pk=result.budget_id)


class BudgetPDFDownloadView(ProviderRequiredMixin, View):
    http_method_names = ["get"]

    def get(self, request, pk: int) -> HttpResponse:
        use_case = build_generate_budget_pdf_use_case()
        try:
            result = use_case.execute(
                GenerateBudgetPdfRequest(
                    budget_id=pk,
                    provider_id=self.provider.pk,
                )
            )
        except BudgetNotFoundError as exc:
            raise Http404(str(exc)) from exc

        response = HttpResponse(result.content, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="{result.filename}"'
        )
        return response


class BudgetDeleteView(ProviderRequiredMixin, DeleteView):
    model = Budget
    template_name = "budgets/budget_confirm_delete.html"
    context_object_name = "budget"
    success_url = reverse_lazy("budget_list")

    def get_queryset(self) -> QuerySet[Budget]:
        return (
            super()
            .get_queryset()
            .filter(service_provider=self.provider)
            .select_related("client")
            .prefetch_related("services", "products__product")
        )

    def _redirect_if_not_deletable(self, request):
        if not self.object.is_deletable:
            messages.warning(
                request,
                (
                    f"Orçamentos com status {self.object.get_status_display()} "
                    "não podem ser excluídos."
                ),
            )
            return redirect("budget_detail", pk=self.object.pk)
        return None

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        blocked_response = self._redirect_if_not_deletable(request)
        if blocked_response is not None:
            return blocked_response
        return self.render_to_response(self.get_context_data(object=self.object))

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        blocked_response = self._redirect_if_not_deletable(request)
        if blocked_response is not None:
            return blocked_response
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, "Orçamento excluído com sucesso.")
        return super().form_valid(form)
