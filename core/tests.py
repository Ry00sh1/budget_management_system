import io
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from budget_manager.settings import _load_dotenv
from budgets.models import Budget
from catalog.models import Product
from clients.models import Client
from core.db_backup import (
    DatabaseBackupError,
    create_sqlite_backup,
    restore_sqlite_backup,
    verify_sqlite_file,
)
from providers.test_utils import create_test_provider


class HomeViewTests(TestCase):
    def setUp(self):
        self.user, self.provider = create_test_provider()
        self.client.force_login(self.user)
        self.customer = Client.objects.create(
            service_provider=self.provider,
            name="Maria Silva",
            email="maria@exemplo.com",
            cpf_cnpj="52998224725",
            telephone_number="11987654321",
            client_type=Client.ClientType.INDIVIDUAL,
        )
        Product.objects.create(
            service_provider=self.provider,
            name="Notebook",
            price=Decimal("2500.00"),
            ncm="84713012",
        )
        Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.DRAFT,
        )
        Budget.objects.create(
            service_provider=self.provider,
            client=self.customer,
            status=Budget.Status.NF_ISSUED,
        )

    def test_home_renders_dashboard_with_counts_and_pdf_for_all_statuses(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/home.html")
        self.assertEqual(response.context["clients_count"], 1)
        self.assertEqual(response.context["products_count"], 1)
        self.assertEqual(response.context["draft_budgets_count"], 1)
        self.assertEqual(response.context["nf_issued_budgets_count"], 1)
        self.assertEqual(response.context["total_budgets_count"], 2)
        self.assertContains(response, "Maria Silva")
        self.assertContains(response, self.provider.name)
        self.assertContains(response, "Editar informações")

        draft = Budget.objects.get(status=Budget.Status.DRAFT)
        issued = Budget.objects.get(status=Budget.Status.NF_ISSUED)
        self.assertContains(response, reverse("budget_pdf", args=[issued.pk]))
        self.assertContains(response, reverse("budget_pdf", args=[draft.pk]))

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
            Budget.objects.create(
                service_provider=self.provider,
                client=self.customer,
                status=Budget.Status.DRAFT,
            )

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

    def test_docker_env_overrides_db_path_and_csrf_origins(self):
        env = os.environ.copy()
        env["DJANGO_DEBUG"] = "false"
        env["DJANGO_SECRET_KEY"] = "test-secret-key-for-docker-check"
        env["DJANGO_DB_PATH"] = "/tmp/custom_budget_data/db.sqlite3"
        env["DJANGO_CSRF_TRUSTED_ORIGINS"] = "https://orcamentos.exemplo.com, http://localhost:8001"
        env["DJANGO_BACKUP_RETENTION_COUNT"] = "7"
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import budget_manager.settings as s; "
                    "assert str(s.DATABASES['default']['NAME']) == '/tmp/custom_budget_data/db.sqlite3'; "
                    "assert s.CSRF_TRUSTED_ORIGINS == ['https://orcamentos.exemplo.com', 'http://localhost:8001']; "
                    "assert s.BACKUP_RETENTION_COUNT == 7"
                ),
            ],
            cwd=str(settings.BASE_DIR),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class DatabaseBackupTests(TestCase):
    def _create_sample_sqlite(self, path: Path, rows: list[str]) -> None:
        conn = sqlite3.connect(str(path))
        try:
            conn.execute("CREATE TABLE items (name TEXT NOT NULL)")
            conn.executemany("INSERT INTO items (name) VALUES (?)", [(r,) for r in rows])
            conn.commit()
        finally:
            conn.close()

    def _read_sample_rows(self, path: Path) -> list[str]:
        conn = sqlite3.connect(str(path))
        try:
            return [row[0] for row in conn.execute("SELECT name FROM items ORDER BY rowid").fetchall()]
        finally:
            conn.close()

    def test_backup_and_restore_roundtrip_with_pre_restore_snapshot(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            db_path = root / "data" / "db.sqlite3"
            backup_dir = root / "backups"
            db_path.parent.mkdir(parents=True)
            self._create_sample_sqlite(db_path, ["orcamento-1", "orcamento-2"])

            backup_file, removed = create_sqlite_backup(db_path, backup_dir, keep=5)
            self.assertTrue(backup_file.is_file())
            self.assertEqual(backup_file.suffix, ".gz")
            self.assertEqual(removed, [])

            # Altera o banco apos o backup para confirmar que a restauracao reverte os dados
            conn = sqlite3.connect(str(db_path))
            try:
                conn.execute("DELETE FROM items")
                conn.execute("INSERT INTO items (name) VALUES (?)", ("dado-errado",))
                conn.commit()
            finally:
                conn.close()

            pre_restore = restore_sqlite_backup(
                backup_file, db_path, pre_backup_dir=backup_dir
            )
            self.assertIsNotNone(pre_restore)
            assert pre_restore is not None
            self.assertTrue(pre_restore.is_file())
            self.assertTrue(pre_restore.name.startswith("pre_restore_"))

            verify_sqlite_file(db_path)
            self.assertEqual(
                self._read_sample_rows(db_path), ["orcamento-1", "orcamento-2"]
            )

    def test_backup_retention_keeps_only_most_recent_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            db_path = root / "db.sqlite3"
            backup_dir = root / "backups"
            backup_dir.mkdir()
            self._create_sample_sqlite(db_path, ["item-a"])

            # Cria arquivos mais antigos simulados para testar a rotacao deterministica
            for stamp in ("20260101_000001", "20260101_000002", "20260101_000003"):
                (backup_dir / f"budget_manager_{stamp}.sqlite3.gz").write_bytes(b"old")

            newest, removed = create_sqlite_backup(db_path, backup_dir, keep=2)
            remaining = sorted(p.name for p in backup_dir.iterdir())

            self.assertEqual(len(removed), 2)
            self.assertEqual(len(remaining), 2)
            self.assertIn(newest.name, remaining)
            self.assertIn("budget_manager_20260101_000003.sqlite3.gz", remaining)

    def test_restore_rejects_corrupted_file_without_overwriting_database(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            db_path = root / "db.sqlite3"
            self._create_sample_sqlite(db_path, ["intacto"])

            corrupted = root / "quebrado.sqlite3.gz"
            corrupted.write_bytes(b"nao-e-um-gzip-valido")

            with self.assertRaises(DatabaseBackupError):
                restore_sqlite_backup(corrupted, db_path)

            self.assertEqual(self._read_sample_rows(db_path), ["intacto"])

    def test_management_commands_backup_db_and_restore_db(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            db_path = root / "db.sqlite3"
            backup_dir = root / "backups"
            self._create_sample_sqlite(db_path, ["via-comando"])

            out = io.StringIO()
            with mock.patch(
                "core.management.commands.backup_db.get_sqlite_db_path",
                return_value=db_path,
            ):
                call_command(
                    "backup_db",
                    output_dir=str(backup_dir),
                    keep=3,
                    stdout=out,
                )

            self.assertIn("Backup criado com sucesso", out.getvalue())
            created_files = list(backup_dir.glob("budget_manager_*.sqlite3.gz"))
            self.assertEqual(len(created_files), 1)

            conn = sqlite3.connect(str(db_path))
            try:
                conn.execute("DELETE FROM items")
                conn.commit()
            finally:
                conn.close()

            restore_out = io.StringIO()
            with (
                mock.patch(
                    "core.management.commands.restore_db.get_sqlite_db_path",
                    return_value=db_path,
                ),
                self.settings(BACKUP_DIR=backup_dir),
            ):
                call_command(
                    "restore_db",
                    str(created_files[0]),
                    yes=True,
                    stdout=restore_out,
                )

            self.assertIn("Banco restaurado com sucesso", restore_out.getvalue())
            self.assertEqual(self._read_sample_rows(db_path), ["via-comando"])

            with mock.patch(
                "core.management.commands.backup_db.get_sqlite_db_path",
                return_value=db_path,
            ):
                with self.assertRaises(CommandError):
                    call_command("backup_db", keep=-1)


class FrontendCurrencyScriptTests(TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js não disponível no ambiente.")
    def test_currency_paste_and_format_helpers(self):
        script_path = Path(settings.BASE_DIR) / "core/static/js/main.js"
        js_check = (
            f"const assert = require('node:assert/strict');"
            f"const {{ formatDigitsAsBRL, parsePastedCurrencyToDigits, reindexFormsetAttribute }} = require({str(script_path)!r});"
            "const paste = (v) => formatDigitsAsBRL(parsePastedCurrencyToDigits(v));"
            "assert.equal(paste('100'), '100,00');"
            "assert.equal(paste('R$ 50'), '50,00');"
            "assert.equal(paste('1.500'), '1.500,00');"
            "assert.equal(paste('1.250,90'), '1.250,90');"
            "assert.equal(paste('45,9'), '45,90');"
            "assert.equal(paste('45.90'), '45,90');"
            "assert.equal(paste(''), '');"
            "assert.equal(reindexFormsetAttribute('services-2-description', 'services', 0), 'services-0-description');"
            "assert.equal(reindexFormsetAttribute('id_services-2-value', 'services', 1), 'id_services-1-value');"
            "assert.equal(reindexFormsetAttribute('id_products-3-product_search', 'products', 0), 'id_products-0-product_search');"
            "assert.equal(reindexFormsetAttribute('id_products-3-product_listbox', 'products', 0), 'id_products-0-product_listbox');"
            "assert.equal(reindexFormsetAttribute('unrelated-2-field', 'services', 0), 'unrelated-2-field');"
        )
        result = subprocess.run(
            ["node", "-e", js_check],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_stylesheet_enforces_hidden_attribute_override(self):
        css_path = Path(settings.BASE_DIR) / "core/static/css/style.css"
        css_content = css_path.read_text(encoding="utf-8")
        self.assertIn("[hidden] {\n  display: none !important;\n}", css_content)
