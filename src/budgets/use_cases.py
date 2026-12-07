from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Any, Protocol

from budgets.domain import (
    BudgetNotFoundError,
    ConcurrentStatusChangeError,
    get_status_label,
    validate_status_transition,
)


@dataclass(frozen=True)
class BudgetStatusRecord:
    budget_id: int
    status: str


@dataclass(frozen=True)
class ChangeBudgetStatusRequest:
    budget_id: int
    provider_id: int
    new_status: str


@dataclass(frozen=True)
class ChangeBudgetStatusResult:
    budget_id: int
    new_status: str
    status_label: str


class BudgetStatusRepository(Protocol):
    def atomic(self) -> AbstractContextManager[None]: ...

    def get_for_status_update(
        self, budget_id: int, provider_id: int
    ) -> BudgetStatusRecord | None: ...

    def update_status_if_matches(
        self,
        budget_id: int,
        provider_id: int,
        expected_status: str,
        new_status: str,
    ) -> bool: ...


class ChangeBudgetStatus:
    def __init__(self, repository: BudgetStatusRepository) -> None:
        self._repository = repository

    def execute(self, request: ChangeBudgetStatusRequest) -> ChangeBudgetStatusResult:
        with self._repository.atomic():
            record = self._repository.get_for_status_update(
                budget_id=request.budget_id,
                provider_id=request.provider_id,
            )
            if record is None:
                raise BudgetNotFoundError(
                    f"Orçamento #{request.budget_id} não encontrado."
                )

            validated_status = validate_status_transition(
                record.status, request.new_status
            )
            updated = self._repository.update_status_if_matches(
                budget_id=record.budget_id,
                provider_id=request.provider_id,
                expected_status=record.status,
                new_status=validated_status,
            )
            if not updated:
                raise ConcurrentStatusChangeError(
                    "O status deste orçamento foi alterado simultaneamente. Tente novamente."
                )

        return ChangeBudgetStatusResult(
            budget_id=record.budget_id,
            new_status=validated_status,
            status_label=get_status_label(validated_status),
        )


@dataclass(frozen=True)
class GenerateBudgetPdfRequest:
    budget_id: int
    provider_id: int


@dataclass(frozen=True)
class GenerateBudgetPdfResult:
    filename: str
    content: bytes


class BudgetPdfRepository(Protocol):
    def get_for_pdf(self, budget_id: int, provider_id: int) -> Any | None: ...


class PdfRenderer(Protocol):
    def render(self, budget: Any) -> bytes: ...


class GenerateBudgetPdf:
    def __init__(
        self,
        repository: BudgetPdfRepository,
        renderer: PdfRenderer,
    ) -> None:
        self._repository = repository
        self._renderer = renderer

    def execute(self, request: GenerateBudgetPdfRequest) -> GenerateBudgetPdfResult:
        budget = self._repository.get_for_pdf(
            budget_id=request.budget_id,
            provider_id=request.provider_id,
        )
        if budget is None:
            raise BudgetNotFoundError(
                f"Orçamento #{request.budget_id} não encontrado."
            )

        pdf_bytes = self._renderer.render(budget)
        return GenerateBudgetPdfResult(
            filename=f"orcamento-{request.budget_id}.pdf",
            content=pdf_bytes,
        )
