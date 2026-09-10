from typing import Any

from django.db.models import QuerySet
from django.db import transaction
from django.views.generic import CreateView, ListView
from django.urls import reverse_lazy
from django.shortcuts import redirect

from budgets.models import Budget
from budgets.forms import BudgetForm, ServiceFormSet, BudgetProductFormSet


class BudgetCreateView(CreateView):
    model = Budget
    form_class = BudgetForm
    template_name = "budgets/budget_form.html"
    success_url = reverse_lazy("budget_list")

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)

        if self.request.POST:
            context["service_formset"] = ServiceFormSet(
                self.request.POST, prefix="services"
            )
            context["budgetproduct_formset"] = BudgetProductFormSet(
                self.request.POST, prefix="products"
            )
        else:
            context["service_formset"] = ServiceFormSet(prefix="services")
            context["budgetproduct_formset"] = BudgetProductFormSet(prefix="products")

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

            return redirect(self.get_success_url())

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
    paginate_by = 10

    def get_paginate_by(self, queryset: QuerySet):
        value = self.request.GET.get("paginate", "10")
        try:
            page_size = int(value)
        except ValueError:
            page_size = 10

        return max(1, min(page_size, 100))
