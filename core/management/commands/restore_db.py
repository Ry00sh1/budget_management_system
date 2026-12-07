from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.db_backup import (
    DatabaseBackupError,
    get_sqlite_db_path,
    restore_sqlite_backup,
)


class Command(BaseCommand):
    help = "Valida e restaura um backup (.sqlite3 ou .sqlite3.gz) para o banco SQLite atual."

    def add_arguments(self, parser):
        parser.add_argument(
            "backup_file",
            type=str,
            help="Caminho do arquivo de backup (.sqlite3 ou .sqlite3.gz).",
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Confirma a substituição do banco atual sem solicitar prompt interativo.",
        )
        parser.add_argument(
            "--no-pre-backup",
            action="store_true",
            help="Não cria backup automático de segurança antes de restaurar.",
        )

    def handle(self, *args, **options):
        backup_file = Path(options["backup_file"])
        confirmed: bool = options["yes"]
        pre_backup_dir = None if options["no_pre_backup"] else Path(settings.BACKUP_DIR)

        try:
            target_db = get_sqlite_db_path()
        except DatabaseBackupError as exc:
            raise CommandError(str(exc)) from exc

        if not confirmed:
            answer = input(
                f"Isso substituirá o banco atual ({target_db}) pelo backup {backup_file}. "
                "Digite 'sim' para confirmar: "
            ).strip().lower()
            if answer not in ("sim", "s", "yes", "y"):
                raise CommandError("Restauração cancelada pelo usuário.")

        try:
            pre_restore = restore_sqlite_backup(
                backup_file,
                target_db,
                pre_backup_dir=pre_backup_dir,
            )
        except DatabaseBackupError as exc:
            raise CommandError(str(exc)) from exc

        if pre_restore is not None:
            self.stdout.write(f"Backup pré-restauração salvo em: {pre_restore}")
        self.stdout.write(
            self.style.SUCCESS(f"Banco restaurado com sucesso a partir de: {backup_file}")
        )
