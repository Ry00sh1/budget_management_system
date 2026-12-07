from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.db_backup import (
    DatabaseBackupError,
    create_sqlite_backup,
    get_sqlite_db_path,
)


class Command(BaseCommand):
    help = "Cria um backup consistente (online-safe) do banco SQLite com rotação opcional."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output-dir",
            type=str,
            default=str(settings.BACKUP_DIR),
            help="Diretório onde o backup será salvo (padrão: settings.BACKUP_DIR).",
        )
        parser.add_argument(
            "--keep",
            type=int,
            default=settings.BACKUP_RETENTION_COUNT,
            help="Quantidade máxima de backups recentes a manter (0 desativa rotação).",
        )
        parser.add_argument(
            "--no-compress",
            action="store_true",
            help="Salva o arquivo .sqlite3 sem compactação gzip.",
        )

    def handle(self, *args, **options):
        output_dir = Path(options["output_dir"])
        keep: int = options["keep"]
        compress: bool = not options["no_compress"]

        if keep < 0:
            raise CommandError("O parâmetro --keep deve ser maior ou igual a zero.")

        try:
            source_db = get_sqlite_db_path()
            backup_path, removed = create_sqlite_backup(
                source_db,
                output_dir,
                compress=compress,
                keep=keep,
            )
        except DatabaseBackupError as exc:
            raise CommandError(str(exc)) from exc

        size_kb = backup_path.stat().st_size / 1024
        self.stdout.write(
            self.style.SUCCESS(
                f"Backup criado com sucesso: {backup_path} ({size_kb:.1f} KiB)"
            )
        )
        if removed:
            self.stdout.write(
                f"Rotação aplicada: {len(removed)} backup(s) antigo(s) removido(s)."
            )
