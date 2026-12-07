#!/bin/sh
set -eu

DB_DIR="$(dirname "${DJANGO_DB_PATH:-/app/data/db.sqlite3}")"
BACKUP_DIR="${DJANGO_BACKUP_DIR:-/app/backups}"

if [ "$(id -u)" = "0" ]; then
  APP_UID="$(id -u appuser)"
  APP_GID="$(id -g appuser)"
  mkdir -p "$DB_DIR" "$BACKUP_DIR"
  chown "$APP_UID:$APP_GID" "$DB_DIR" "$BACKUP_DIR"

  if [ "${1:-}" = "gunicorn" ]; then
    setpriv --reuid="$APP_UID" --regid="$APP_GID" --init-groups -- python src/manage.py migrate --noinput
  fi

  exec setpriv --reuid="$APP_UID" --regid="$APP_GID" --init-groups -- "$@"
fi

mkdir -p "$DB_DIR" "$BACKUP_DIR"

if [ "${1:-}" = "gunicorn" ]; then
  python src/manage.py migrate --noinput
fi

exec "$@"
