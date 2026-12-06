from django.template.loader import render_to_string
from weasyprint import HTML

from budgets.models import Budget


def render_budget_pdf_html(budget: Budget) -> str:
    return render_to_string("budgets/budget_pdf.html", {"budget": budget})


def render_budget_pdf(budget: Budget) -> bytes:
    html_content = render_budget_pdf_html(budget)
    pdf_bytes = HTML(string=html_content).write_pdf()
    if pdf_bytes is None:
        raise RuntimeError(f"Falha ao gerar PDF para o orçamento #{budget.pk}.")
    return pdf_bytes
