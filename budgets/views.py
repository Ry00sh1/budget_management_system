from typing import Any

from django.contrib import messages
from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from budgets.forms import BudgetForm, BudgetProductFormSet, ServiceFormSet
from budgets.models import Budget


class BudgetCreateView(CreateView):
    model = Budget
    form_class = BudgetForm
    template_name = "budgets/budget_form.html"
    success_url = reverse_lazy("budget_list")

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.setdefault("service_formset", ServiceFormSet(prefix="services"))
        context.setdefault(
            "budgetproduct_formset", BudgetProductFormSet(prefix="products")
        )
        return context

    def post(self, request, *args, **kwargs):
        self.object = None

        form = self.get_form()
        service_formset = ServiceFormSet(request.POST, prefix="services")
        budgetproduct_formset = BudgetProductFormSet(request.POST, prefix="products")

        if (
            form.is_valid()
            and service_formset.is_valid()
            and budgetproduct_formset.is_valid()
        ):
            with transaction.atomic():
                budget = form.save()
                self.object = budget

                service_formset.instance = budget
                service_formset.save()

                budgetproduct_formset.instance = budget
                budgetproduct_formset.save()

            messages.success(request, f"Orçamento #{budget.pk} criado com sucesso.")
            return redirect("budget_detail", pk=budget.pk)

        return self.render_to_response(
            self.get_context_data(
                form=form,
                service_formset=service_formset,
                budgetproduct_formset=budgetproduct_formset,
            )
        )


class BudgetListView(ListView):
    model = Budget
    template_name = "budgets/budget_list.html"
    context_object_name = "budgets"

    def get_queryset(self) -> QuerySet[Budget]:
        qs = super().get_queryset().select_related("client").order_by("-id")
        status = self.request.GET.get("status")
        if status and status in Budget.Status.values:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["status_choices"] = Budget.Status.choices
        context["current_status"] = self.request.GET.get("status", "")
        return context

    def get_paginate_by(self, queryset: QuerySet):
        value = self.request.GET.get("paginate", "10")
        try:
            page_size = int(value)
        except ValueError:
            page_size = 10

        return max(1, min(page_size, 100))


class BudgetDetailView(DetailView):
    model = Budget
    template_name = "budgets/budget_detail.html"
    context_object_name = "budget"

    def get_queryset(self) -> QuerySet[Budget]:
        return (
            super()
            .get_queryset()
            .select_related("client")
            .prefetch_related("services", "products__product")
        )


class BudgetUpdateView(UpdateView):
    model = Budget
    form_class = BudgetForm
    template_name = "budgets/budget_form.html"

    def get_success_url(self) -> str:
        return reverse("budget_detail", kwargs={"pk": self.object.pk})

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.setdefault(
            "service_formset", ServiceFormSet(instance=self.object, prefix="services")
        )
        context.setdefault(
            "budgetproduct_formset",
            BudgetProductFormSet(instance=self.object, prefix="products"),
        )
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        form = self.get_form()
        service_formset = ServiceFormSet(
            request.POST, instance=self.object, prefix="services"
        )
        budgetproduct_formset = BudgetProductFormSet(
            request.POST, instance=self.object, prefix="products"
        )

        if (
            form.is_valid()
            and service_formset.is_valid()
            and budgetproduct_formset.is_valid()
        ):
            with transaction.atomic():
                budget = form.save()
                self.object = budget
                service_formset.save()
                budgetproduct_formset.save()

            messages.success(request, f"Orçamento #{budget.pk} atualizado com sucesso.")
            return redirect(self.get_success_url())

        return self.render_to_response(
            self.get_context_data(
                form=form,
                service_formset=service_formset,
                budgetproduct_formset=budgetproduct_formset,
            )
        )


class BudgetDeleteView(DeleteView):
    model = Budget
    template_name = "budgets/budget_confirm_delete.html"
    context_object_name = "budget"
    success_url = reverse_lazy("budget_list")

    def form_valid(self, form):
        messages.success(self.request, "Orçamento excluído com sucesso.")
        return super().form_valid(form)
