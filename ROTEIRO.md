# Budget Manager

Sistema Django para gerenciamento de clientes, produtos e orçamentos.

## Estado atual

### Concluído
- [x] Django configurado (Python 3.13+, gerenciamento de dependências com `uv`).
- [x] Modelos criados para `clients` (`Client`), `catalog` (`Product`) e `budgets` (`Budget`, `Service`, `BudgetProduct`).
- [x] Campos monetários em `DecimalField` e timestamps (`created_at` e `updated_at`) adicionados a todos os modelos.
- [x] Validações de modelo implementadas (preço, valor, quantidade, descrição, telefone, CPF/CNPJ e `unique=True` em `cpf_cnpj`).
- [x] `__str__` implementado em `Client`, `Product`, `Service` e `Budget`.
- [x] Migrações de `clients` e `catalog` criadas e aplicadas.
- [x] 18 testes de modelos implementados (`clients`: 4, `catalog`: 4, `budgets`: 10).
- [x] Formulário, CBVs (`List`, `Create`, `Detail`, `Update`, `Delete` + busca `?q=`) e URLs de `clients` criados e conectados em `/clientes/`.
- [x] Formulários e formsets de orçamento (`BudgetForm`, `ServiceForm`, `BudgetProductForm`, `ServiceFormSet`, `BudgetProductFormSet`) criados em `budgets/forms.py`.
- [x] `BudgetListView` (com paginação) e `BudgetCreateView` (com `transaction.atomic()`) criadas em `budgets/views.py`, além de `budgets/urls.py` inicial.
- [x] Layout base `core/templates/core/base.html` criado (ainda não commitado).

### Pendências e ajustes rápidos identificados
- [ ] Corrigir bug em `budgets/views.py` (linha 24): `BudgetCreateView.get_context_data` instancia `ServiceFormSet(prefix="products")` em vez de `BudgetProductFormSet(prefix="products")`.
- [ ] Gerar e versionar a migração inicial de `budgets` (`budgets/migrations/` ainda não existe no repositório).
- [ ] Registrar `ClientAdmin` em `clients/admin.py` (classe definida, mas sem `@admin.register(Client)`) e registrar `Product` em `catalog/admin.py`.
- [x] Corrigir mensagem de validação em `clients/models.py` (linha 46): para Pessoa Jurídica, alterar `"CPF válido"` para `"CNPJ válido"`.
- [ ] Implementar a rota `core:home` referenciada em `core/templates/core/base.html`.
- [ ] Conectar `/orcamentos/` e `/produtos/` em `budget_manager/urls.py`.
- [ ] Criar os templates HTML de todos os apps e os testes automatizados de formulários, views e rotas.

## Primeiro acesso

O projeto usa Python 3.13 ou superior e as dependências são gerenciadas pelo `uv`.

```bash
uv run python manage.py makemigrations
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Depois, acesse <http://127.0.0.1:8000/admin/>.

## Objetivo do primeiro marco (MVP)

O primeiro fluxo completo deve permitir:

1. Cadastrar um cliente.
2. Cadastrar um produto.
3. Criar um orçamento para o cliente.
4. Adicionar um serviço.
5. Adicionar um produto e sua quantidade.
6. Visualizar subtotais e o total geral do orçamento.

Quando esse fluxo funcionar pela interface web e com testes automatizados, o projeto terá uma primeira versão real do sistema.

## Ordem recomendada de desenvolvimento

### 1. Estabilizar os modelos e o banco

**Situação: quase concluído (falta apenas a migração de `budgets` e pequenos ajustes).**

Implementado em `budgets/models.py`, `catalog/models.py` e `clients/models.py`:

- [x] `DecimalField` para valores monetários.
- [x] `__str__` em `Client`, `Product`, `Service` e `Budget`.
- [x] Validações de preço, quantidade, telefone e CPF/CNPJ.
- [x] `unique=True` em `Client.cpf_cnpj`.
- [x] `created_at` e `updated_at` em todos os modelos.
- [x] Corrigir mensagem de erro de CNPJ em `clients/models.py` (linha 46).
- [ ] Adicionar métodos/properties de cálculo de totais em `Budget` (total de serviços, total de produtos e total geral).
- [ ] Criar e aplicar `budgets/migrations/` (`uv run python manage.py makemigrations budgets && uv run python manage.py migrate`).

Confirme o estado com:

```bash
uv run python manage.py showmigrations
uv run python manage.py test
```

### 2. Melhorar o admin

**Situação: parcialmente concluído.**

- [x] `Budget`, `Service` e `BudgetProduct` registrados em `budgets/admin.py`.
- [x] Classe `ClientAdmin` iniciada em `clients/admin.py`.
- [ ] Registrar de fato `Client` com `ClientAdmin` em `clients/admin.py` (`@admin.register(Client)`), adicionando `search_fields` (`name`, `cpf_cnpj`) e `list_filter` (`client_type`).
- [ ] Registrar `Product` em `catalog/admin.py` com `list_display` e `search_fields` (`name`, `ncm`).
- [ ] Configurar `ModelAdmin` para `Budget` (com `list_display`, `list_filter` por `status` e inlines de `Service` e `BudgetProduct`, se desejado).

### 3. Configurar o app `core` e o layout base

**Situação: iniciado.**

- [x] `core/templates/core/base.html` criado (já inclui navegação, área de `messages` e blocos `title`, `navigation`, `content`, `extra_css`, `extra_js`).
- [ ] Criar `HomeView` em `core/views.py` exibindo resumo do sistema:
  - quantidade de clientes;
  - quantidade de produtos;
  - orçamentos em rascunho;
  - orçamentos confirmados.
- [ ] Criar `core/urls.py` com `app_name = "core"` e rota `""` nomeada `"home"` (necessária para o `{% url 'core:home' %}` já presente no `base.html`).
- [ ] Criar `core/templates/core/home.html` estendendo `core/base.html`.
- [ ] Conectar `path("", include("core.urls"))` em `budget_manager/urls.py`.
- [ ] Adicionar links de navegação para Clientes, Produtos e Orçamentos no `base.html` e criar arquivos estáticos iniciais (`css/style.css` e `js/main.js`, ou remover a referência enquanto não existirem).
- [ ] Adicionar testes para a página inicial em `core/tests.py`.

### 4. Finalizar o CRUD de clientes

**Situação: backend concluído; faltam templates e testes web.**

- [x] `ClientForm` em `clients/forms.py`.
- [x] Views `ClientListView` (com busca `?q=` por nome ou CPF/CNPJ), `ClientCreateView`, `ClientDetailView`, `ClientUpdateView` e `ClientDeleteView` em `clients/views.py`.
- [x] Rotas em `clients/urls.py` conectadas em `/clientes/` no `budget_manager/urls.py`.
- [ ] Criar os templates em `clients/templates/clients/`:
  - `client_list.html`
  - `client_detail.html`
  - `client_create.html` e `client_update.html` (ou unificar ambos em `client_form.html`, ajustando `template_name` nas views)
  - `client_confirm_delete.html`
- [ ] Adicionar testes de formulários, views, busca e URLs em `clients/tests.py`.

### 5. Implementar o CRUD de produtos (`catalog`)

**Situação: pendente (apenas model e testes de model existem).**

Seguir o mesmo padrão usado em `clients`:

- [ ] Criar `ProductForm` em `catalog/forms.py`.
- [ ] Criar CBVs (`List`, `Create`, `Detail`, `Update`, `Delete`, com busca por nome ou NCM) em `catalog/views.py`.
- [ ] Criar `catalog/urls.py` e conectar `/produtos/` em `budget_manager/urls.py`.
- [ ] Criar os templates em `catalog/templates/catalog/`.
- [ ] Adicionar testes de formulários, views e URLs em `catalog/tests.py` (incluindo rejeição de preço zero/negativo).

### 6. Finalizar o fluxo de orçamentos (`budgets`)

**Situação: em andamento.**

- [x] `BudgetForm`, `ServiceForm`, `BudgetProductForm`, `ServiceFormSet` e `BudgetProductFormSet` em `budgets/forms.py`.
- [x] `BudgetListView` (com paginação configurável) e `BudgetCreateView` (salvando orçamento + formsets em `transaction.atomic()`).
- [x] `budgets/urls.py` criado com `budget_list` e `budget_create`.
- [ ] Corrigir o bug em `budgets/views.py` (linha 24): usar `BudgetProductFormSet(prefix="products")` em `get_context_data`.
- [ ] Conectar `path("orcamentos/", include("budgets.urls"))` em `budget_manager/urls.py`.
- [ ] Implementar cálculos de totais no modelo `Budget`:
  - subtotal de serviços;
  - subtotal de produtos;
  - total geral.
- [ ] Implementar `BudgetDetailView`, `BudgetUpdateView` (com os dois formsets vinculados à `instance`) e `BudgetDeleteView`, e descomentar as rotas em `budgets/urls.py`.
- [ ] Definir e validar transições de status (`DRAFT`, `SENT`, `CONFIRMED`, `CANCELLED`).
- [ ] Criar os templates em `budgets/templates/budgets/`:
  - `budget_list.html`
  - `budget_detail.html` (exibindo serviços, produtos, subtotais e total geral)
  - `budget_form.html` (incluindo `management_form` de ambos os formsets)
  - `budget_confirm_delete.html`
- [ ] Adicionar testes de formsets, views, URLs, totais e fluxo completo em `budgets/tests.py`.

### 7. Consolidar rotas do projeto

**Situação: parcialmente concluído (`/admin/` e `/clientes/` conectados).**

Rotas alvo em `budget_manager/urls.py`:

```text
/                         -> core (home / dashboard)
/admin/                   -> Django Admin
/clientes/                -> clients (já conectado)
/produtos/                -> catalog
/orcamentos/              -> budgets
```

### 8. Cobertura de testes automatizados

**Situação: parcialmente concluído (18 testes de modelos existem).**

Priorize adicionar testes para:

- [x] Validações básicas e timestamps dos modelos (`Client`, `Product`, `Budget`, `Service`, `BudgetProduct`).
- [x] Cálculo de `BudgetProduct.total_price`.
- [ ] Validações de CPF/CNPJ em `Client.clean()` (PF com 11 dígitos, PJ com 14 dígitos e unicidade).
- [ ] Cálculo dos totais do `Budget` (serviços, produtos e total geral).
- [ ] Transições válidas e inválidas de status do orçamento.
- [ ] Formulários e formsets rejeitando valores inválidos.
- [ ] Views, templates, busca (`?q=`), paginação, respostas `404` e fluxo CRUD completo de `clients`, `catalog`, `budgets` e `core`.

Execute os testes com:

```bash
uv run python manage.py test
```

### 9. Preparar segurança e produção (pós-MVP)

**Situação: pendente.** Fazer depois que o fluxo principal estiver funcionando.

- [ ] Mover `SECRET_KEY` para variável de ambiente.
- [ ] Separar configurações de desenvolvimento e produção (`DEBUG`, `ALLOWED_HOSTS`).
- [ ] Configurar `LANGUAGE_CODE = "pt-br"` e arquivos estáticos para produção.
- [ ] Adicionar autenticação (`LoginRequiredMixin`) e permissões.
- [ ] Atualizar o `README.md` com instruções completas de execução e fluxos.
- [ ] Configurar formatação, lint e execução automática de testes (CI).

## Próximas tarefas recomendadas (ordem imediata)

1. **Ajustes rápidos e migração**: gerar `budgets/migrations/`, rodar `migrate` e `test`, corrigir `BudgetProductFormSet` em `budgets/views.py:24` e registrar `Client` e `Product` no admin.
2. **Ativar a base visual (`core`)**: criar `HomeView`, `core/urls.py` (`core:home`), `home.html`, ligar `/` em `budget_manager/urls.py` e testar.
3. **Fechar `clients`**: criar os templates de clientes estendendo `core/base.html` e adicionar testes de CRUD/busca/forms.
4. **Criar CRUD de `catalog`**: `forms.py`, `views.py`, `urls.py`, templates e testes automatizados.
5. **Fechar `budgets`**: conectar `/orcamentos/`, adicionar propriedades de totais em `Budget`, implementar `Detail`/`Update`/`Delete`, criar templates com formsets e cobrir o fluxo completo com testes.
6. **Organizar o Git**: commitar os novos arquivos e decidir se os documentos de apoio (`ROTEIRO.md`, `COMANDOS.md`, `DUVIDAS_E_RESPOSTAS.md`) permanecem versionados ou entram no `.gitignore`.

## Critério para considerar o MVP concluído

O MVP estará concluído quando for possível, pela interface web e com testes automatizados:

1. Cadastrar, listar, buscar, editar e excluir clientes.
2. Cadastrar, listar, editar e excluir produtos.
3. Criar e editar um orçamento para um cliente.
4. Adicionar e remover serviços e produtos no orçamento.
5. Visualizar subtotais e total geral.
6. Alterar e validar o status do orçamento.
