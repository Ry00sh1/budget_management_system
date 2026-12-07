#!/bin/sh
set -eu

INTERVAL="${BACKUP_INTERVAL_SECONDS:-86400}"
KEEP="${DJANGO_BACKUP_RETENTION_COUNT:-14}"
ON_START="${BACKUP_ON_START:-true}"
DB_PATH="${DJANGO_DB_PATH:-/app/data/db.sqlite3}"

stop_requested=0
sleep_pid=""
handle_signal() {
  stop_requested=1
  if [ -n "$sleep_pid" ]; then
    kill "$sleep_pid" 2>/dev/null || true
  fi
}
trap handle_signal INT TERM

run_backup() {
  if [ ! -f "$DB_PATH" ]; then
    echo "[db-backup] Banco ainda não encontrado em $DB_PATH; aguardando próximo ciclo."
    return 0
  fi
  echo "[db-backup] Iniciando backup em $(date -Iseconds)..."
  if ! python src/manage.py backup_db --keep "$KEEP"; then
    echo "[db-backup] ERRO ao executar backup; nova tentativa no próximo ciclo." >&2
  fi
}

if [ "$ON_START" = "true" ] || [ "$ON_START" = "1" ]; then
  wait_attempts=0
  while [ ! -f "$DB_PATH" ] && [ "$wait_attempts" -lt 30 ] && [ "$stop_requested" -eq 0 ]; do
    wait_attempts=$((wait_attempts + 1))
    sleep 1
  done
  if [ "$stop_requested" -eq 0 ]; then
    run_backup
  fi
fi

while [ "$stop_requested" -eq 0 ]; do
  sleep "$INTERVAL" &
  sleep_pid=$!
  wait "$sleep_pid" 2>/dev/null || true
  if [ "$stop_requested" -eq 0 ]; then
    run_backup
  fi
done

echo "[db-backup] Serviço de backup encerrado."
