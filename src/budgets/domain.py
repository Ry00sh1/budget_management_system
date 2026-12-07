from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class BudgetDomainError(Exception):
    """Erro base para violações de regra de negócio em orçamentos."""


class InvalidStatusTransitionError(BudgetDomainError):
    """Erro lançado quando uma transição de status viola o pipeline."""


class BudgetNotEditableError(BudgetDomainError):
    """Erro lançado ao tentar editar um orçamento fora do status editável."""


class BudgetNotDeletableError(BudgetDomainError):
    """Erro lançado ao tentar excluir um orçamento fora do status excluível."""


class BudgetNotFoundError(BudgetDomainError):
    """Erro lançado quando o orçamento não existe para o prestador."""


class ConcurrentStatusChangeError(BudgetDomainError):
    """Erro lançado quando o status foi alterado simultaneamente."""


class BudgetStatus(StrEnum):
    DRAFT = "DRAFT"
    SENT = "SENT"
    NF_CONFIRMED = "NF_CONFIRMED"
    NF_ISSUED = "NF_ISSUED"
    CANCELLED = "CANCELLED"


STATUS_LABELS: dict[str, str] = {
    BudgetStatus.DRAFT: "Rascunho",
    BudgetStatus.SENT: "Enviado",
    BudgetStatus.NF_CONFIRMED: "Emissão de NF Confirmada",
    BudgetStatus.NF_ISSUED: "NF Emitida",
    BudgetStatus.CANCELLED: "Cancelado",
}

ALLOWED_STATUS_TRANSITIONS: dict[str, tuple[str, ...]] = {
    BudgetStatus.DRAFT: (BudgetStatus.SENT,),
    BudgetStatus.SENT: (
        BudgetStatus.DRAFT,
        BudgetStatus.NF_CONFIRMED,
        BudgetStatus.CANCELLED,
    ),
    BudgetStatus.NF_CONFIRMED: (BudgetStatus.NF_ISSUED,),
    BudgetStatus.NF_ISSUED: (),
    BudgetStatus.CANCELLED: (),
}

EDITABLE_STATUSES: frozenset[str] = frozenset({BudgetStatus.DRAFT})
DELETABLE_STATUSES: frozenset[str] = frozenset({BudgetStatus.DRAFT})
FINALIZED_STATUSES: frozenset[str] = frozenset(
    {BudgetStatus.NF_ISSUED, BudgetStatus.CANCELLED}
)

STATUS_ACTION_META: dict[str, tuple[str, str]] = {
    BudgetStatus.SENT: ("Enviar orçamento", "btn--primary"),
    BudgetStatus.DRAFT: ("Voltar para rascunho", "btn--secondary"),
    BudgetStatus.NF_CONFIRMED: ("Confirmar emissão de NF", "btn--primary"),
    BudgetStatus.NF_ISSUED: ("Marcar NF emitida", "btn--primary"),
    BudgetStatus.CANCELLED: ("Cancelar orçamento", "btn--danger"),
}

PIPELINE_SEQUENCE: tuple[str, ...] = (
    BudgetStatus.DRAFT,
    BudgetStatus.SENT,
    BudgetStatus.NF_CONFIRMED,
    BudgetStatus.NF_ISSUED,
)


@dataclass(frozen=True)
class BudgetTotals:
    services_total: Decimal
    products_total: Decimal

    @property
    def total(self) -> Decimal:
        return self.services_total + self.products_total


@dataclass(frozen=True)
class StatusAction:
    status: str
    label: str
    variant: str


@dataclass(frozen=True)
class PipelineStep:
    code: str
    label: str
    state: str


def get_status_label(status: str) -> str:
    return STATUS_LABELS.get(status, status)


def is_valid_status(status: str) -> bool:
    return status in STATUS_LABELS


def is_editable_status(status: str) -> bool:
    return status in EDITABLE_STATUSES


def is_deletable_status(status: str) -> bool:
    return status in DELETABLE_STATUSES


def is_finalized_status(status: str) -> bool:
    return status in FINALIZED_STATUSES


def get_allowed_next_statuses(status: str) -> tuple[str, ...]:
    return ALLOWED_STATUS_TRANSITIONS.get(status, ())


def validate_new_budget_status(status: str) -> None:
    if not is_valid_status(status):
        raise InvalidStatusTransitionError("Informe um status válido para o orçamento.")
    if status != BudgetStatus.DRAFT:
        raise InvalidStatusTransitionError(
            "Novos orçamentos devem ser criados com o status Rascunho."
        )


def validate_status_transition(current_status: str, new_status: str) -> str:
    if not is_valid_status(new_status):
        raise InvalidStatusTransitionError("Informe um status válido para o orçamento.")

    if current_status == new_status:
        return new_status

    allowed = get_allowed_next_statuses(current_status)
    if new_status not in allowed:
        current_label = get_status_label(current_status)
        new_label = get_status_label(new_status)
        raise InvalidStatusTransitionError(
            f"Não é possível alterar o status de {current_label} para {new_label}."
        )
    return new_status


def ensure_editable(status: str) -> None:
    if not is_editable_status(status):
        raise BudgetNotEditableError(
            f"Orçamentos com status {get_status_label(status)} não podem ser editados."
        )


def ensure_deletable(status: str) -> None:
    if not is_deletable_status(status):
        raise BudgetNotDeletableError(
            f"Orçamentos com status {get_status_label(status)} não podem ser excluídos."
        )


def calculate_line_total(quantity: int, unit_price: Decimal) -> Decimal:
    return quantity * unit_price


def calculate_budget_totals(
    service_values: Iterable[Decimal],
    product_totals: Iterable[Decimal],
) -> BudgetTotals:
    services_sum = sum(service_values, Decimal("0.00"))
    products_sum = sum(product_totals, Decimal("0.00"))
    return BudgetTotals(services_total=services_sum, products_total=products_sum)


def build_next_status_actions(status: str) -> list[StatusAction]:
    return [
        StatusAction(
            status=next_status,
            label=STATUS_ACTION_META[next_status][0],
            variant=STATUS_ACTION_META[next_status][1],
        )
        for next_status in get_allowed_next_statuses(status)
        if next_status in STATUS_ACTION_META
    ]


def build_pipeline_steps(status: str) -> list[PipelineStep]:
    current_idx = PIPELINE_SEQUENCE.index(status) if status in PIPELINE_SEQUENCE else -1
    return [
        PipelineStep(
            code=code,
            label=get_status_label(code),
            state=(
                "done"
                if current_idx >= 0 and idx < current_idx
                else ("current" if idx == current_idx else "upcoming")
            ),
        )
        for idx, code in enumerate(PIPELINE_SEQUENCE)
    ]
