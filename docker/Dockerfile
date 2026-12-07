# syntax=docker/dockerfile:1

FROM python:3.13-slim-bookworm AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project


FROM python:3.13-slim-bookworm AS runtime

ARG APP_UID=1000
ARG APP_GID=1000

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ="America/Sao_Paulo" \
    PYTHONPATH="/app/src" \
    PATH="/app/.venv/bin:${PATH}" \
    DJANGO_SETTINGS_MODULE="budget_manager.settings" \
    DJANGO_DB_PATH="/app/data/db.sqlite3" \
    DJANGO_BACKUP_DIR="/app/backups"

# Dependências nativas de runtime para geração de PDF com WeasyPrint, fontes e fuso horário
RUN apt-get update && apt-get install -y --no-install-recommends \
    libcairo2 \
    libffi8 \
    libgdk-pixbuf-2.0-0 \
    libglib2.0-0 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libpangoft2-1.0-0 \
    shared-mime-info \
    fonts-dejavu-core \
    fonts-liberation \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid "${APP_GID}" appuser \
    && useradd --uid "${APP_UID}" --gid "${APP_GID}" --create-home --shell /bin/sh appuser

WORKDIR /app

COPY --from=builder --chown=appuser:appuser /app/.venv /app/.venv
COPY --chown=appuser:appuser src /app/src
COPY --chown=appuser:appuser docker /app/docker

RUN chmod +x /app/docker/entrypoint.sh /app/docker/backup-loop.sh \
    && mkdir -p /app/data /app/backups /app/staticfiles \
    && DJANGO_DEBUG=true python src/manage.py collectstatic --noinput \
    && chown -R appuser:appuser /app/data /app/backups /app/staticfiles

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; hosts=[h.strip() for h in os.environ.get('DJANGO_ALLOWED_HOSTS','').split(',') if h.strip() and h.strip()!='*']; host=hosts[0].lstrip('.') if hosts else '127.0.0.1'; req=urllib.request.Request('http://127.0.0.1:8000/entrar/', headers={'Host': host}); urllib.request.urlopen(req, timeout=4)"

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["gunicorn", "budget_manager.wsgi:application", "--chdir", "/app/src", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4", "--timeout", "60"]
