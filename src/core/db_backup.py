from __future__ import annotations

import gzip
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path

from django.conf import settings
from django.db import connections
from django.utils import timezone


class DatabaseBackupError(Exception):
    """Erro operacional ao criar ou restaurar backups SQLite."""


def get_sqlite_db_path() -> Path:
    db_config = settings.DATABASES["default"]
    engine = str(db_config.get("ENGINE", ""))
    if "sqlite3" not in engine:
        raise DatabaseBackupError(
            f"O backup nativo suporta apenas SQLite (engine atual: {engine})."
        )
    raw_name = str(db_config.get("NAME", ""))
    if not raw_name or raw_name == ":memory:" or raw_name.startswith("file::memory:"):
        raise DatabaseBackupError(
            "Não é possível executar backup em banco SQLite em memória."
        )
    return Path(raw_name)


def verify_sqlite_file(db_path: Path) -> None:
    if not db_path.is_file() or db_path.stat().st_size == 0:
        raise DatabaseBackupError(f"Arquivo SQLite ausente ou vazio: {db_path}")

    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(str(db_path))
        row = conn.execute("PRAGMA quick_check;").fetchone()
    except sqlite3.DatabaseError as exc:
        raise DatabaseBackupError(f"Arquivo SQLite inválido ou corrompido: {exc}") from exc
    finally:
        if conn is not None:
            conn.close()

    if not row or row[0] != "ok":
        detail = row[0] if row else "sem resposta"
        raise DatabaseBackupError(
            f"Verificação de integridade do SQLite falhou: {detail}"
        )


def _build_backup_path(output_dir: Path, prefix: str, compress: bool) -> Path:
    ext = ".sqlite3.gz" if compress else ".sqlite3"
    now = timezone.localtime()
    candidate = output_dir / f"{prefix}_{now.strftime('%Y%m%d_%H%M%S')}{ext}"
    if candidate.exists():
        candidate = output_dir / f"{prefix}_{now.strftime('%Y%m%d_%H%M%S_%f')}{ext}"
    return candidate


def prune_old_backups(output_dir: Path, prefix: str, keep: int) -> list[Path]:
    if keep <= 0 or not output_dir.is_dir():
        return []

    matching = sorted(
        (
            path
            for path in output_dir.iterdir()
            if path.is_file()
            and path.name.startswith(f"{prefix}_")
            and (path.name.endswith(".sqlite3") or path.name.endswith(".sqlite3.gz"))
        ),
        key=lambda p: p.name,
        reverse=True,
    )

    removed: list[Path] = []
    for stale in matching[keep:]:
        stale.unlink(missing_ok=True)
        removed.append(stale)
    return removed


def create_sqlite_backup(
    source_db: Path,
    output_dir: Path,
    *,
    prefix: str = "budget_manager",
    compress: bool = True,
    keep: int | None = None,
) -> tuple[Path, list[Path]]:
    if not source_db.is_file():
        raise DatabaseBackupError(
            f"Banco de dados não encontrado em {source_db}."
        )

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        final_path = _build_backup_path(output_dir, prefix=prefix, compress=compress)

        with tempfile.TemporaryDirectory(dir=output_dir) as tmpdir:
            tmp_dir = Path(tmpdir)
            snapshot_path = tmp_dir / "snapshot.sqlite3"

            src_conn: sqlite3.Connection | None = None
            dst_conn: sqlite3.Connection | None = None
            try:
                src_conn = sqlite3.connect(str(source_db), timeout=30.0)
                dst_conn = sqlite3.connect(str(snapshot_path))
                src_conn.backup(dst_conn)
            except sqlite3.DatabaseError as exc:
                raise DatabaseBackupError(
                    f"Falha ao copiar snapshot do banco SQLite: {exc}"
                ) from exc
            finally:
                if dst_conn is not None:
                    dst_conn.close()
                if src_conn is not None:
                    src_conn.close()

            verify_sqlite_file(snapshot_path)

            if compress:
                gz_tmp = tmp_dir / "snapshot.sqlite3.gz"
                with snapshot_path.open("rb") as src_f, gzip.open(
                    gz_tmp, "wb", compresslevel=6
                ) as gz_f:
                    shutil.copyfileobj(src_f, gz_f)
                os.replace(gz_tmp, final_path)
            else:
                os.replace(snapshot_path, final_path)
    except PermissionError as exc:
        raise DatabaseBackupError(
            f"Sem permissão de escrita no diretório de backups ({output_dir}): {exc}"
        ) from exc
    except OSError as exc:
        raise DatabaseBackupError(
            f"Erro de sistema de arquivos ao salvar backup em {output_dir}: {exc}"
        ) from exc

    removed = prune_old_backups(output_dir, prefix=prefix, keep=keep) if keep is not None else []
    return final_path, removed


def restore_sqlite_backup(
    backup_file: Path,
    target_db: Path,
    *,
    pre_backup_dir: Path | None = None,
) -> Path | None:
    if not backup_file.is_file():
        raise DatabaseBackupError(
            f"Arquivo de backup não encontrado: {backup_file}"
        )

    target_db.parent.mkdir(parents=True, exist_ok=True)
    pre_restore_path: Path | None = None

    with tempfile.TemporaryDirectory(dir=target_db.parent) as tmpdir:
        staged_db = Path(tmpdir) / "restore.sqlite3"

        try:
            if backup_file.name.endswith(".gz"):
                with gzip.open(backup_file, "rb") as src_gz, staged_db.open(
                    "wb"
                ) as dst_f:
                    shutil.copyfileobj(src_gz, dst_f)
            else:
                shutil.copy2(backup_file, staged_db)
        except (OSError, EOFError, gzip.BadGzipFile) as exc:
            raise DatabaseBackupError(
                f"Não foi possível ler ou descompactar o backup: {exc}"
            ) from exc

        verify_sqlite_file(staged_db)

        if pre_backup_dir is not None and target_db.is_file():
            try:
                pre_restore_path, _ = create_sqlite_backup(
                    target_db,
                    pre_backup_dir,
                    prefix="pre_restore",
                    compress=True,
                )
            except DatabaseBackupError:
                pre_backup_dir.mkdir(parents=True, exist_ok=True)
                raw_fallback = _build_backup_path(
                    pre_backup_dir, prefix="pre_restore_raw", compress=False
                )
                shutil.copy2(target_db, raw_fallback)
                pre_restore_path = raw_fallback

        connections.close_all()

        os.replace(staged_db, target_db)
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(f"{target_db}{suffix}")
            sidecar.unlink(missing_ok=True)

    return pre_restore_path
