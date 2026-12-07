from __future__ import annotations

from contextlib import AbstractContextManager

from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone
from weasyprint import HTML

from budgets.models import Budget
from budgets.use_cases import (
    BudgetStatusRecord,
    ChangeBudgetStatus,
    GenerateBudgetPdf,
)


def render_budget_pdf_html(budget: Budget) -> str:
    return render_to_string("budgets/budget_pdf.html", {"budget": budget})


def render_budget_pdf(budget: Budget) -> bytes:
    html_content = render_budget_pdf_html(budget)
    pdf_bytes = HTML(string=html_content).write_pdf()
    if pdf_bytes is None:
        raise RuntimeError(f"Falha ao gerar PDF para o orçamento #{budget.pk}.")
    return pdf_bytes


class DjangoBudgetStatusRepository:
    def atomic(self) -> AbstractContextManager[None]:
        return transaction.atomic()

    def get_for_status_update(
        self, budget_id: int, provider_id: int
    ) -> BudgetStatusRecord | None:
        # shortcut: select_for_update() is a no-op on SQLite; locks rows on PostgreSQL/MySQL
        row = (
            Budget.objects.select_for_update()
            .filter(pk=budget_id, service_provider_id=provider_id)
            .values("id", "status")
            .first()
        )
        if row is None:
            return None
        return BudgetStatusRecord(budget_id=row["id"], status=row["status"])

    def update_status_if_matches(
        self,
        budget_id: int,
        provider_id: int,
        expected_status: str,
        new_status: str,
    ) -> bool:
        updated = Budget.objects.filter(
            pk=budget_id,
            service_provider_id=provider_id,
            status=expected_status,
        ).update(status=new_status, updated_at=timezone.now())
        return bool(updated)


class DjangoBudgetPdfRepository:
    def get_for_pdf(self, budget_id: int, provider_id: int) -> Budget | None:
        return (
            Budget.objects.filter(pk=budget_id, service_provider_id=provider_id)
            .select_related("client", "service_provider")
            .prefetch_related("services", "products__product")
            .first()
        )


class WeasyPrintPdfRenderer:
    def render(self, budget: Budget) -> bytes:
        return render_budget_pdf(budget)


def build_change_budget_status_use_case() -> ChangeBudgetStatus:
    return ChangeBudgetStatus(repository=DjangoBudgetStatusRepository())


def build_generate_budget_pdf_use_case() -> GenerateBudgetPdf:
    return GenerateBudgetPdf(
        repository=DjangoBudgetPdfRepository(),
        renderer=WeasyPrintPdfRenderer(),
    )
