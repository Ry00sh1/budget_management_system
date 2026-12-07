# Budget Manager

Sistema Django para gestão de prestadores de serviços, clientes, catálogo de produtos e orçamentos com serviços, itens, pipeline de status e geração de PDF.

## Estrutura do projeto

- `src/` — código da aplicação Django (`budget_manager`, `budgets`, `catalog`, `clients`, `providers`, `common`, `core` e `manage.py`)
- `docker/` — `Dockerfile`, `entrypoint.sh` e `backup-loop.sh`
- `docs/` — documentação auxiliar (`ANOTACOES.md`, `COMANDOS.md`, `ROTEIRO.md`)

## Requisitos

### Execução com Docker (recomendado para deploy)

- Docker Engine e Docker Compose (`docker compose`)

### Execução local (desenvolvimento)

- Python 3.13+
- [`uv`](https://docs.astral.sh/uv/) para gerenciamento de dependências
- Bibliotecas nativas do sistema para geração de PDF com WeasyPrint (`libpango`, `libcairo` e `libgobject` em ambientes Linux)

## Execução com Docker e Docker Compose

1. Crie o arquivo `.env` a partir do modelo e defina uma `DJANGO_SECRET_KEY` segura:

```bash
cp .env.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
```

2. Suba a aplicação e o serviço automático de backup:

```bash
docker compose up -d --build
```

A aplicação ficará disponível em `http://localhost:8001/` (porta configurável via `APP_PORT` no `.env`).

- O banco SQLite fica persistido no volume Docker `budget_data` (`/app/data/db.sqlite3`).
- Os backups compactados (`.sqlite3.gz`) ficam salvos na pasta local `./backups` com rotação automática.
- As migrações são aplicadas automaticamente na inicialização do container `web`.

### Verificação de logs

```bash
# Logs de todos os serviços em tempo real (Ctrl+C para sair sem parar os containers)
docker compose logs -f

# Logs de um serviço específico
docker compose logs -f web
docker compose logs -f db-backup

# Últimas 100 linhas com data/hora em tempo real
docker compose logs -f -t --tail 100 web

# Alternativa por nome do container (Docker puro)
docker logs -f budget-manager-web
```

Flags úteis: `-f` (acompanhar em tempo real), `--tail N` (últimas `N` linhas), `-t` (exibir timestamps) e `--since 10m` (filtrar por janela de tempo, ex.: `10m`, `1h`).

## Backup e restauração do banco de dados

Os backups utilizam a API nativa `sqlite3.Connection.backup()` (consistentes mesmo com a aplicação online), validam integridade com `PRAGMA quick_check` e aplicam rotação automática (`DJANGO_BACKUP_RETENTION_COUNT`, padrão `14`).

### Backup automático (Docker Compose)

O serviço `db-backup` cria um backup na inicialização (`BACKUP_ON_START=true`) e repete automaticamente a cada `BACKUP_INTERVAL_SECONDS` (padrão `86400` = 24h), salvando em `./backups/`.

### Backup manual sob demanda

```bash
# Via Docker Compose
docker compose exec -u appuser web python src/manage.py backup_db

# Localmente (sem Docker)
uv run python src/manage.py backup_db
```

Opções úteis: `--output-dir <pasta>`, `--keep <quantidade>` (`0` desativa rotação) e `--no-compress`.

### Restauração de backup

Antes de substituir o banco atual, o comando valida o arquivo de backup e gera automaticamente uma cópia de segurança `pre_restore_*.sqlite3.gz`.

```bash
# Via Docker Compose (recomendado pausar o serviço web durante a restauração)
docker compose stop web db-backup
docker compose run --rm web python src/manage.py restore_db /app/backups/<arquivo>.sqlite3.gz --yes
docker compose start web db-backup

# Localmente (sem Docker)
uv run python src/manage.py restore_db backups/<arquivo>.sqlite3.gz
```

## Execução local (sem Docker)

```bash
uv sync
uv run python src/manage.py migrate
uv run python src/manage.py createsuperuser
uv run python src/manage.py runserver
```

Acesse:

- `/entrar/` e `/cadastro/` — Login e cadastro de prestador de serviços
- `/` — Painel inicial com resumo e orçamentos recentes
- `/clientes/` — Cadastro, busca, edição e exclusão de clientes (PF/PJ)
- `/produtos/` — Cadastro, busca, edição e exclusão de produtos
- `/orcamentos/` — Criação, edição com serviços/produtos, pipeline de status e download em PDF (`/orcamentos/<id>/pdf/`)
- `/admin/` — Administração Django

## Fluxo de status dos orçamentos

- Novos orçamentos iniciam em **Rascunho (`DRAFT`)**.
- Pipeline permitido:
  - `Rascunho` → `Enviado`
  - `Enviado` → `Rascunho`, `Emissão de NF Confirmada`, `Cancelado`
  - `Emissão de NF Confirmada` → `NF Emitida`
  - `NF Emitida` e `Cancelado` → etapas finais (sem alterações permitidas)
- A edição de itens é liberada apenas em **Rascunho**, e o download em **PDF** está disponível em qualquer etapa do fluxo.

## Validação e testes

```bash
uv run python src/manage.py check
uv run python src/manage.py test -v 2
PYTHONPATH=src uv run python -m unittest src/budgets/test_domain.py -v
uv run python -m pyright
```
