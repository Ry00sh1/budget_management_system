# Budget Manager

Sistema Django para gerenciamento de clientes, produtos e orçamentos.

## Estado atual

### MVP concluído
- [x] Django configurado (Python 3.13+, `LANGUAGE_CODE = "pt-br"`, gerenciamento de dependências com `uv`).
- [x] Modelos criados e validados para `clients` (`Client`), `catalog` (`Product`) e `budgets` (`Budget`, `Service`, `BudgetProduct`), com `DecimalField`, timestamps e `__str__`.
- [x] Migrações criadas e aplicadas para todos os apps (`clients`, `catalog`, `budgets`).
- [x] Django Admin configurado para `Client`, `Product`, `Budget` (com inlines de `Service` e `BudgetProduct`), `Service` e `BudgetProduct`.
- [x] App `core` com layout base (`core/templates/core/base.html`), assets estáticos e painel inicial (`HomeView`) com resumo e orçamentos recentes.
- [x] CRUD web completo de `clients` (`/clientes/`) com busca `?q=` por nome ou CPF/CNPJ e pré-seleção de cliente ao criar orçamento.
- [x] CRUD web completo de `catalog` (`/produtos/`) com busca `?q=` por nome ou NCM.
- [x] CRUD web completo de `budgets` (`/orcamentos/`) com formsets dinâmicos de serviços e produtos, cálculos de subtotais/total geral sem N+1, paginação e filtro por status.
- [x] Máquina de estados e validação de transições de status (`DRAFT` → `SENT`/`CANCELLED`, `SENT` → `DRAFT`/`CONFIRMED`/`CANCELLED`, `CONFIRMED` → `CANCELLED`), bloqueio de edição para orçamentos finalizados/cancelados e ações rápidas na tela de detalhes.
- [x] Exportação em PDF (A4 via WeasyPrint) exclusiva para orçamentos finalizados (`CONFIRMED`) em `/orcamentos/<id>/pdf/`, com bloqueio HTTP `403` para demais status.
- [x] Cobertura de testes automatizados para modelos, formulários, formsets, transições de status, exportação em PDF, views, buscas, paginação e respostas `404`.

## Primeiro acesso

O projeto usa Python 3.13 ou superior e as dependências são gerenciadas pelo `uv`.

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Depois, acesse <http://127.0.0.1:8000/> ou <http://127.0.0.1:8000/admin/>.

## Critérios do MVP (concluídos)

1. [x] Cadastrar, listar, buscar, editar e excluir clientes.
2. [x] Cadastrar, listar, buscar, editar e excluir produtos.
3. [x] Criar e editar um orçamento para um cliente.
4. [x] Adicionar e remover serviços e produtos no orçamento.
5. [x] Visualizar subtotais e total geral.
6. [x] Alterar e validar o status do orçamento.
7. [x] Baixar orçamento finalizado (`Confirmado`) em formato PDF.

## Rotas consolidadas

```text
/                         -> core (home / dashboard)
/admin/                   -> Django Admin
/clientes/                -> clients
/produtos/                -> catalog
/orcamentos/              -> budgets (CRUD, /<id>/status/ e /<id>/pdf/)
```

## Próxima etapa — Segurança e produção (pós-MVP)

- [ ] Mover `SECRET_KEY` para variável de ambiente.
- [ ] Separar configurações de desenvolvimento e produção (`DEBUG`, `ALLOWED_HOSTS`).
- [ ] Configurar arquivos estáticos para produção (ex.: `STATIC_ROOT` / WhiteNoise).
- [ ] Adicionar autenticação (`LoginRequiredMixin`) e permissões.
- [ ] Configurar formatação, lint e execução automática de testes em CI.
