# Comandos do projeto

Este documento explica os principais comandos usados no projeto Budget Manager, para que servem e quando devem ser executados.

## `uv run`

```bash
uv run python manage.py check
```

Executa um comando usando o ambiente virtual e as dependencias gerenciadas pelo `uv`.

O `uv` pode criar o ambiente `.venv`, instalar as dependencias e executar o comando dentro do ambiente correto.

Use `uv run` sempre que quiser executar Python, Django, Pyright ou outro comando instalado pelas dependencias do projeto.

## Comandos do Django

### `check`

```bash
uv run python manage.py check
```

Verifica problemas na configuracao do Django, nos modelos, nas URLs e em outras partes conhecidas pelo framework.

Nao altera o banco de dados.

Use depois de alterar configuracoes, modelos, URLs ou views.

### `makemigrations`

```bash
uv run python manage.py makemigrations
```

Compara os modelos Python com as migracoes existentes e cria arquivos de migracao quando encontra alteracoes.

Normalmente nao altera o banco diretamente.

Use depois de alterar campos, relacionamentos ou opcoes dos modelos.

### `migrate`

```bash
uv run python manage.py migrate
```

Aplica as migracoes no banco de dados. Esse comando cria ou altera as tabelas usadas pelo Django e pelas aplicacoes do projeto.

Use depois de `makemigrations` e ao configurar o projeto pela primeira vez.

A sequencia recomendada e:

```bash
uv run python manage.py makemigrations
uv run python manage.py migrate
```

### `makemigrations --check --dry-run`

```bash
uv run python manage.py makemigrations --check --dry-run
```

Verifica se existem alteracoes nos modelos sem migracao correspondente.

- `--dry-run`: apenas simula a operacao;
- `--check`: retorna erro se houver migracoes pendentes.

Use antes de enviar alteracoes para o repositorio ou em verificacoes automatizadas.

### `showmigrations`

```bash
uv run python manage.py showmigrations
```

Lista as migracoes conhecidas e mostra o estado de cada uma.

```text
[X] 0001_initial
[ ] 0002_alter_product_price
```

- `[X]`: migracao aplicada;
- `[ ]`: migracao pendente.

Use para descobrir se o banco esta atualizado.

### `migrate --plan`

```bash
uv run python manage.py migrate --plan
```

Mostra quais operacoes de migracao serao executadas, sem aplica-las.

Use antes de `migrate` quando quiser revisar as alteracoes previstas.

### `test`

```bash
uv run python manage.py test
```

Executa todos os testes do projeto.

O Django cria um banco temporario, executa os testes e depois remove esse banco.

Use depois de implementar ou alterar modelos, formularios, views e URLs.

Para executar apenas alguns testes:

```bash
uv run python manage.py test clients.tests catalog.tests budgets.tests
```

### `runserver`

```bash
uv run python manage.py runserver
```

Inicia o servidor local de desenvolvimento, normalmente em:

```text
http://127.0.0.1:8000/
```

Use para testar a aplicacao manualmente no navegador. Nao use esse servidor em producao.

### `createsuperuser`

```bash
uv run python manage.py createsuperuser
```

Cria um usuario administrador para acessar o painel `/admin/`.

Use quando precisar testar o Django Admin pela primeira vez ou criar outro administrador.

### `check --deploy`

```bash
uv run python manage.py check --deploy
```

Executa verificacoes relacionadas a producao e seguranca.

Pode alertar sobre `DEBUG=True`, `SECRET_KEY` insegura, `ALLOWED_HOSTS` vazio, HTTPS e cookies seguros.

Use antes de publicar a aplicacao.

## Pyright

### Analise completa

```bash
uv run pyright
```

Executa a analise estatica de tipos em Python.

Pode encontrar:

- atributos inexistentes;
- retornos com tipo incorreto;
- argumentos incompatíveis;
- variaveis usadas com tipos inesperados.

Use depois de alterar codigo Python.

### Analise de arquivos especificos

```bash
uv run pyright budgets/models.py
```

Analisa somente os arquivos informados.

Use para obter um resultado mais rapido enquanto trabalha em uma parte especifica do projeto.

## Python direto no terminal

### `python -c`

```bash
uv run python -c "print('teste')"
```

Executa um pequeno trecho de Python diretamente no terminal, sem criar um arquivo.

Pode ser usado para verificar rapidamente:

- valores de retorno;
- comportamento de um modelo;
- rotas registradas;
- modelos registrados no admin;
- acesso ao banco.

Use para diagnosticos curtos e descartaveis.

## Git

### `git status --short`

```bash
git status --short
```

Mostra os arquivos modificados, novos ou nao rastreados.

Exemplo:

```text
M budgets/models.py
?? COMANDOS.md
```

- `M`: arquivo modificado;
- `??`: arquivo novo ainda nao rastreado.

Use antes e depois de trabalhar para acompanhar as alteracoes.

### `git diff`

```bash
git diff
```

Mostra as alteracoes feitas nos arquivos rastreados.

Para um arquivo especifico:

```bash
git diff -- budgets/models.py
```

Use para revisar o que foi alterado antes de criar um commit.

#### Quando o terminal parece travado

Quando a saida do `git diff` e grande, o Git pode abrir um pager, normalmente o `less`. O terminal nao esta travado: ele esta aguardando comandos de navegacao.

Para sair do pager, pressione:

```text
q
```

Para interromper o comando, pressione:

```text
Ctrl + C
```

Para executar o diff sem abrir o pager:

```bash
git --no-pager diff
```

Ou, para um arquivo especifico:

```bash
git --no-pager diff -- budgets/models.py
```

Tambem e possivel desativar o pager permanentemente:

```bash
git config --global core.pager cat
```

Use `git --no-pager diff` pontualmente quando quiser manter o pager disponivel para diffs grandes.

### `git diff --check`

```bash
git diff --check
```

Procura problemas simples de formatacao nas alteracoes, principalmente espacos sobrando no final das linhas.

Use antes de um commit.

### `git log -1 --oneline`

```bash
git log -1 --oneline
```

Mostra o commit mais recente em formato resumido.

Use para identificar o ponto atual do historico do projeto.

## Operadores do terminal

### `&&`

```bash
comando1 && comando2
```

Executa `comando2` somente se `comando1` terminar com sucesso.

Exemplo:

```bash
uv run python manage.py check && uv run python manage.py test
```

Nesse caso, os testes so executam se o `check` passar.

### `&`

```bash
comando1 & comando2
```

Coloca `comando1` em segundo plano e inicia `comando2` imediatamente.

Evite usar isso para comandos dependentes, como migracoes:

```bash
uv run python manage.py makemigrations & uv run python manage.py migrate
```

O `migrate` pode iniciar antes que `makemigrations` termine.

Prefira:

```bash
uv run python manage.py makemigrations && uv run python manage.py migrate
```

## Sequencia recomendada de trabalho

Para uma alteracao comum nos modelos:

```bash
uv run python manage.py check
uv run python manage.py makemigrations
uv run python manage.py migrate
uv run python manage.py test
uv run pyright
uv run python manage.py check --deploy
```

Para testar a aplicacao no navegador:

```bash
uv run python manage.py runserver
```

Antes de registrar as alteracoes no Git:

```bash
git status --short
git diff
git diff --check
```
