import ast
import unittest
from contextlib import AbstractContextManager, nullcontext
from decimal import Decimal
from pathlib import Path
from typing import Any

from budgets.domain import (
    BudgetNotDeletableError,
    BudgetNotEditableError,
    BudgetNotFoundError,
    BudgetStatus,
    ConcurrentStatusChangeError,
    InvalidStatusTransitionError,
    build_next_status_actions,
    build_pipeline_steps,
    calculate_budget_totals,
    calculate_line_total,
    ensure_deletable,
    ensure_editable,
    is_deletable_status,
    is_editable_status,
    is_finalized_status,
    validate_new_budget_status,
    validate_status_transition,
)
from budgets.use_cases import (
    BudgetStatusRecord,
    ChangeBudgetStatus,
    ChangeBudgetStatusRequest,
    GenerateBudgetPdf,
    GenerateBudgetPdfRequest,
)
from common.validators import (
    digits_only,
    format_brl_decimal,
    format_cpf_cnpj,
    format_phone,
    is_valid_cnpj,
    is_valid_cpf,
    is_valid_phone,
    parse_brl_decimal,
)

SRC_ROOT = Path(__file__).resolve().parent.parent


class InMemoryBudgetStatusRepository:
    def __init__(
        self,
        records: dict[tuple[int, int], str],
        *,
        simulate_conflict: bool = False,
    ) -> None:
        self._records = dict(records)
        self._simulate_conflict = simulate_conflict

    def atomic(self) -> AbstractContextManager[None]:
        return nullcontext()

    def get_for_status_update(
        self, budget_id: int, provider_id: int
    ) -> BudgetStatusRecord | None:
        status = self._records.get((budget_id, provider_id))
        if status is None:
            return None
        return BudgetStatusRecord(budget_id=budget_id, status=status)

    def update_status_if_matches(
        self,
        budget_id: int,
        provider_id: int,
        expected_status: str,
        new_status: str,
    ) -> bool:
        if self._simulate_conflict:
            return False
        key = (budget_id, provider_id)
        if self._records.get(key) != expected_status:
            return False
        self._records[key] = new_status
        return True


class InMemoryBudgetPdfRepository:
    def __init__(self, budgets: dict[tuple[int, int], Any]) -> None:
        self._budgets = dict(budgets)

    def get_for_pdf(self, budget_id: int, provider_id: int) -> Any | None:
        return self._budgets.get((budget_id, provider_id))


class FakePdfRenderer:
    def __init__(self) -> None:
        self.rendered_budgets: list[Any] = []

    def render(self, budget: Any) -> bytes:
        self.rendered_budgets.append(budget)
        return b"%PDF-1.7-fake-content"


class BudgetDomainTests(unittest.TestCase):
    def test_valid_and_invalid_pipeline_transitions(self):
        self.assertEqual(
            validate_status_transition(BudgetStatus.DRAFT, BudgetStatus.SENT),
            BudgetStatus.SENT,
        )
        self.assertEqual(
            validate_status_transition(BudgetStatus.SENT, BudgetStatus.DRAFT),
            BudgetStatus.DRAFT,
        )
        self.assertEqual(
            validate_status_transition(BudgetStatus.SENT, BudgetStatus.NF_CONFIRMED),
            BudgetStatus.NF_CONFIRMED,
        )
        self.assertEqual(
            validate_status_transition(BudgetStatus.SENT, BudgetStatus.CANCELLED),
            BudgetStatus.CANCELLED,
        )
        self.assertEqual(
            validate_status_transition(
                BudgetStatus.NF_CONFIRMED, BudgetStatus.NF_ISSUED
            ),
            BudgetStatus.NF_ISSUED,
        )

        invalid_pairs = [
            (BudgetStatus.DRAFT, BudgetStatus.NF_CONFIRMED),
            (BudgetStatus.DRAFT, BudgetStatus.NF_ISSUED),
            (BudgetStatus.DRAFT, BudgetStatus.CANCELLED),
            (BudgetStatus.NF_CONFIRMED, BudgetStatus.DRAFT),
            (BudgetStatus.NF_CONFIRMED, BudgetStatus.CANCELLED),
            (BudgetStatus.NF_ISSUED, BudgetStatus.DRAFT),
            (BudgetStatus.CANCELLED, BudgetStatus.DRAFT),
            (BudgetStatus.DRAFT, "UNKNOWN"),
        ]
        for current_status, target_status in invalid_pairs:
            with self.subTest(current=current_status, target=target_status):
                with self.assertRaises(InvalidStatusTransitionError):
                    validate_status_transition(current_status, target_status)

    def test_new_budget_must_start_as_draft(self):
        validate_new_budget_status(BudgetStatus.DRAFT)
        with self.assertRaises(InvalidStatusTransitionError):
            validate_new_budget_status(BudgetStatus.SENT)

    def test_status_flags_and_guards(self):
        self.assertTrue(is_editable_status(BudgetStatus.DRAFT))
        self.assertTrue(is_deletable_status(BudgetStatus.DRAFT))
        self.assertFalse(is_finalized_status(BudgetStatus.DRAFT))
        ensure_editable(BudgetStatus.DRAFT)
        ensure_deletable(BudgetStatus.DRAFT)

        for status in (
            BudgetStatus.SENT,
            BudgetStatus.NF_CONFIRMED,
            BudgetStatus.NF_ISSUED,
            BudgetStatus.CANCELLED,
        ):
            self.assertFalse(is_editable_status(status))
            self.assertFalse(is_deletable_status(status))
            with self.assertRaises(BudgetNotEditableError):
                ensure_editable(status)
            with self.assertRaises(BudgetNotDeletableError):
                ensure_deletable(status)

        self.assertTrue(is_finalized_status(BudgetStatus.NF_ISSUED))
        self.assertTrue(is_finalized_status(BudgetStatus.CANCELLED))

    def test_totals_and_pipeline_presentation_helpers(self):
        line_total = calculate_line_total(3, Decimal("45.90"))
        self.assertEqual(line_total, Decimal("137.70"))

        totals = calculate_budget_totals(
            [Decimal("120.00"), Decimal("80.50")],
            [line_total, Decimal("10.00")],
        )
        self.assertEqual(totals.services_total, Decimal("200.50"))
        self.assertEqual(totals.products_total, Decimal("147.70"))
        self.assertEqual(totals.total, Decimal("348.20"))

        sent_actions = build_next_status_actions(BudgetStatus.SENT)
        self.assertEqual(
            [action.status for action in sent_actions],
            [BudgetStatus.DRAFT, BudgetStatus.NF_CONFIRMED, BudgetStatus.CANCELLED],
        )

        steps = build_pipeline_steps(BudgetStatus.NF_CONFIRMED)
        self.assertEqual(
            [(step.code, step.state) for step in steps],
            [
                (BudgetStatus.DRAFT, "done"),
                (BudgetStatus.SENT, "done"),
                (BudgetStatus.NF_CONFIRMED, "current"),
                (BudgetStatus.NF_ISSUED, "upcoming"),
            ],
        )


class BudgetUseCasesTests(unittest.TestCase):
    def test_change_budget_status_succeeds_and_enforces_rules(self):
        repo = InMemoryBudgetStatusRepository({(10, 1): BudgetStatus.DRAFT})
        use_case = ChangeBudgetStatus(repository=repo)

        result = use_case.execute(
            ChangeBudgetStatusRequest(
                budget_id=10, provider_id=1, new_status=BudgetStatus.SENT
            )
        )
        self.assertEqual(result.budget_id, 10)
        self.assertEqual(result.new_status, BudgetStatus.SENT)
        self.assertEqual(result.status_label, "Enviado")

        with self.assertRaises(InvalidStatusTransitionError):
            use_case.execute(
                ChangeBudgetStatusRequest(
                    budget_id=10, provider_id=1, new_status=BudgetStatus.NF_ISSUED
                )
            )

        with self.assertRaises(BudgetNotFoundError):
            use_case.execute(
                ChangeBudgetStatusRequest(
                    budget_id=10, provider_id=999, new_status=BudgetStatus.CANCELLED
                )
            )

    def test_change_budget_status_raises_on_concurrent_conflict(self):
        repo = InMemoryBudgetStatusRepository(
            {(10, 1): BudgetStatus.DRAFT}, simulate_conflict=True
        )
        use_case = ChangeBudgetStatus(repository=repo)

        with self.assertRaises(ConcurrentStatusChangeError):
            use_case.execute(
                ChangeBudgetStatusRequest(
                    budget_id=10, provider_id=1, new_status=BudgetStatus.SENT
                )
            )

    def test_generate_budget_pdf_uses_injected_ports(self):
        fake_budget = {"id": 42, "provider_id": 1}
        repo = InMemoryBudgetPdfRepository({(42, 1): fake_budget})
        renderer = FakePdfRenderer()
        use_case = GenerateBudgetPdf(repository=repo, renderer=renderer)

        result = use_case.execute(GenerateBudgetPdfRequest(budget_id=42, provider_id=1))
        self.assertEqual(result.filename, "orcamento-42.pdf")
        self.assertEqual(result.content, b"%PDF-1.7-fake-content")
        self.assertEqual(renderer.rendered_budgets, [fake_budget])

        with self.assertRaises(BudgetNotFoundError):
            use_case.execute(GenerateBudgetPdfRequest(budget_id=42, provider_id=2))


class CommonValidatorsTests(unittest.TestCase):
    def test_pure_validators_and_currency_helpers(self):
        self.assertEqual(digits_only("529.982.247-25"), "52998224725")
        self.assertTrue(is_valid_cpf("52998224725"))
        self.assertFalse(is_valid_cpf("11111111111"))
        self.assertTrue(is_valid_cnpj("11222333000181"))
        self.assertFalse(is_valid_cnpj("11222333000100"))
        self.assertTrue(is_valid_phone("11987654321"))
        self.assertFalse(is_valid_phone("12345"))
        self.assertEqual(format_cpf_cnpj("52998224725"), "529.982.247-25")
        self.assertEqual(format_phone("11987654321"), "(11) 98765-4321")
        self.assertEqual(format_brl_decimal(Decimal("1250.90")), "1.250,90")
        self.assertEqual(parse_brl_decimal("R$ 1.250,90"), Decimal("1250.90"))
        self.assertEqual(parse_brl_decimal("45.90"), Decimal("45.90"))
        with self.assertRaises(ValueError):
            parse_brl_decimal("abc")


class ArchitectureBoundariesTests(unittest.TestCase):
    def _extract_imports(self, file_path: Path) -> set[str]:
        tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
        imports: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module)
        return imports

    def test_inner_modules_have_no_framework_or_adapter_dependencies(self):
        pure_modules = [
            SRC_ROOT / "common/validators.py",
            SRC_ROOT / "budgets/domain.py",
            SRC_ROOT / "budgets/use_cases.py",
        ]
        forbidden_prefixes = (
            "django",
            "weasyprint",
            "budgets.models",
            "budgets.views",
            "budgets.forms",
            "budgets.services",
        )
        for module_path in pure_modules:
            imports = self._extract_imports(module_path)
            violations = [
                imp
                for imp in imports
                if any(
                    imp == prefix or imp.startswith(f"{prefix}.")
                    for prefix in forbidden_prefixes
                )
            ]
            self.assertEqual(
                violations,
                [],
                f"{module_path.relative_to(SRC_ROOT)} violou a Dependency Rule: {violations}",
            )

    def test_app_component_dependency_graph_is_acyclic(self):
        apps = ("common", "providers", "clients", "catalog", "budgets", "core")
        graph: dict[str, set[str]] = {app: set() for app in apps}

        for app in apps:
            app_dir = SRC_ROOT / app
            for py_file in app_dir.rglob("*.py"):
                if "migrations" in py_file.parts or py_file.name.startswith("test"):
                    continue
                for imp in self._extract_imports(py_file):
                    target_app = imp.split(".", 1)[0]
                    if target_app in graph and target_app != app:
                        graph[app].add(target_app)

        # Deteccao de ciclos via DFS em 3 cores (0=nao visitado, 1=em visita, 2=concluido)
        state: dict[str, int] = {app: 0 for app in apps}

        def dfs(node: str, path: list[str]) -> None:
            state[node] = 1
            for neighbor in sorted(graph[node]):
                if state[neighbor] == 1:
                    cycle = " -> ".join([*path[path.index(neighbor) :], neighbor])
                    self.fail(f"Ciclo detectado no grafo de componentes: {cycle}")
                if state[neighbor] == 0:
                    dfs(neighbor, [*path, neighbor])
            state[node] = 2

        for app in apps:
            if state[app] == 0:
                dfs(app, [app])
