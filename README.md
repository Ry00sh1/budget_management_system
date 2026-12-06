# Budget Manager

Sistema Django para gestão de clientes, catálogo de produtos e orçamentos com serviços, itens, controle de status e exportação de orçamentos finalizados em PDF.

## Requisitos

- Python 3.13+
- [`uv`](https://docs.astral.sh/uv/) para gerenciamento de dependências
- Bibliotecas nativas do sistema para geração de PDF com WeasyPrint (`libpango`, `libcairo` e `libgobject` em ambientes Linux)

## Setup e execução

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Acesse:

- `/` — Painel inicial com resumo e orçamentos recentes
- `/clientes/` — Cadastro, busca, edição e exclusão de clientes (PF/PJ)
- `/produtos/` — Cadastro, busca, edição e exclusão de produtos
- `/orcamentos/` — Criação, edição com serviços/produtos, controle de status e download em PDF (`/orcamentos/<id>/pdf/` para orçamentos confirmados)
- `/admin/` — Administração Django

## Fluxo de status dos orçamentos

- Novos orçamentos iniciam em **Rascunho (`DRAFT`)**.
- Transições permitidas:
  - `Rascunho` → `Enviado`, `Cancelado`
  - `Enviado` → `Rascunho`, `Confirmado`, `Cancelado`
  - `Confirmado` → `Cancelado`
  - `Cancelado` → estado final
- Orçamentos **Confirmados** ficam protegidos contra edição de itens e liberam o download em formato **PDF**.

## Validação e testes

```bash
uv run python manage.py check
uv run python manage.py test -v 2
uv run python -m pyright
```
