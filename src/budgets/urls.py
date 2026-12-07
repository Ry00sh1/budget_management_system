from django.urls import path

from budgets.views import (
    BudgetCreateView,
    BudgetDeleteView,
    BudgetDetailView,
    BudgetListView,
    BudgetPDFDownloadView,
    BudgetStatusUpdateView,
    BudgetUpdateView,
)

urlpatterns = [
    path("", BudgetListView.as_view(), name="budget_list"),
    path("novo/", BudgetCreateView.as_view(), name="budget_create"),
    path("<int:pk>/", BudgetDetailView.as_view(), name="budget_detail"),
    path("<int:pk>/editar/", BudgetUpdateView.as_view(), name="budget_update"),
    path(
        "<int:pk>/status/",
        BudgetStatusUpdateView.as_view(),
        name="budget_status_update",
    ),
    path("<int:pk>/pdf/", BudgetPDFDownloadView.as_view(), name="budget_pdf"),
    path("<int:pk>/excluir/", BudgetDeleteView.as_view(), name="budget_delete"),
]
