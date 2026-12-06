import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from budget_manager.settings import _load_dotenv
from budgets.models import Budget
from catalog.models import Product
from clients.models import Client


class HomeViewTests(TestCase):
    def setUp(self):
        self.customer = Client.objects.create(
            name="Maria Silva",
            cpf_cnpj="52998224725",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        Product.objects.create(
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )
        Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)
        Budget.objects.create(client=self.customer, status=Budget.Status.CONFIRMED)

    def test_home_renders_dashboard_with_counts_in_single_budget_aggregate(self):
        with self.assertNumQueries(6):
            response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/home.html")
        self.assertEqual(response.context["clients_count"], 1)
        self.assertEqual(response.context["products_count"], 1)
        self.assertEqual(response.context["draft_budgets_count"], 1)
        self.assertEqual(response.context["confirmed_budgets_count"], 1)
        self.assertEqual(response.context["total_budgets_count"], 2)
        self.assertContains(response, "Maria Silva")

        draft = Budget.objects.get(status=Budget.Status.DRAFT)
        confirmed = Budget.objects.get(status=Budget.Status.CONFIRMED)
        self.assertContains(response, reverse("budget_pdf", args=[confirmed.pk]))
        self.assertNotContains(response, reverse("budget_pdf", args=[draft.pk]))

    def test_home_renders_empty_state_when_database_is_empty(self):
        Budget.objects.all().delete()
        Product.objects.all().delete()
        Client.objects.all().delete()

        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["clients_count"], 0)
        self.assertEqual(response.context["products_count"], 0)
        self.assertEqual(response.context["total_budgets_count"], 0)
        self.assertContains(response, "Nenhum orçamento cadastrado até o momento.")

    def test_home_limits_recent_budgets_to_five_most_recent(self):
        for _ in range(6):
            Budget.objects.create(client=self.customer, status=Budget.Status.DRAFT)

        response = self.client.get(reverse("core:home"))
        recent = list(response.context["recent_budgets"])

        self.assertEqual(len(recent), 5)
        self.assertEqual(recent, sorted(recent, key=lambda b: b.pk, reverse=True))


class SettingsEnvTests(TestCase):
    def test_production_debug_false_requires_secret_key_env(self):
        env = os.environ.copy()
        env["DJANGO_DEBUG"] = "false"
        env["DJANGO_SECRET_KEY"] = ""
        result = subprocess.run(
            [sys.executable, "-c", "import budget_manager.settings"],
            cwd=str(settings.BASE_DIR),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_load_dotenv_reads_values_and_preserves_existing_env(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text(
                "# comentario\n"
                "\n"
                "TEST_DOTENV_PLAIN=valor\n"
                'TEST_DOTENV_QUOTED="com espacos"\n'
                "TEST_DOTENV_EXISTING=do_arquivo\n",
                encoding="utf-8",
            )
            with mock.patch.dict(
                os.environ, {"TEST_DOTENV_EXISTING": "do_sistema"}, clear=False
            ):
                os.environ.pop("TEST_DOTENV_PLAIN", None)
                os.environ.pop("TEST_DOTENV_QUOTED", None)
                _load_dotenv(env_file)
                self.assertEqual(os.environ["TEST_DOTENV_PLAIN"], "valor")
                self.assertEqual(os.environ["TEST_DOTENV_QUOTED"], "com espacos")
                self.assertEqual(os.environ["TEST_DOTENV_EXISTING"], "do_sistema")


class FrontendCurrencyScriptTests(TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js não disponível no ambiente.")
    def test_currency_paste_and_format_helpers(self):
        script_path = Path(settings.BASE_DIR) / "core/static/js/main.js"
        js_check = (
            f"const assert = require('node:assert/strict');"
            f"const {{ formatDigitsAsBRL, parsePastedCurrencyToDigits }} = require({str(script_path)!r});"
            "const paste = (v) => formatDigitsAsBRL(parsePastedCurrencyToDigits(v));"
            "assert.equal(paste('100'), '100,00');"
            "assert.equal(paste('R$ 50'), '50,00');"
            "assert.equal(paste('1.500'), '1.500,00');"
            "assert.equal(paste('1.250,90'), '1.250,90');"
            "assert.equal(paste('45,9'), '45,90');"
            "assert.equal(paste('45.90'), '45,90');"
            "assert.equal(paste(''), '');"
        )
        result = subprocess.run(
            ["node", "-e", js_check],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
