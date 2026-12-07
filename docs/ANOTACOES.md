# Anotações — Guia de Django e desenvolvimento web

Este arquivo reúne dúvidas recorrentes, anotações, explicações, conceitos, exemplos e boas práticas sobre Django, Docker e desenvolvimento web. O conteúdo está organizado seguindo a **ordem em que cada necessidade surge no ciclo de desenvolvimento de uma aplicação Django**, preservando todas as dúvidas originais como material de consulta reutilizável.

## Mapa das anotações

### Parte 1 — Django (ciclo de desenvolvimento)

1. [Fase 1 — Planejamento e estrutura de uma funcionalidade CRUD](#fase-1--planejamento-e-estrutura-de-uma-funcionalidade-crud)
2. [Fase 2 — Modelos e regras de consistência](#fase-2--modelos-e-regras-de-consistência)
3. [Fase 3 — Formulários e múltiplos registros (`Formsets`)](#fase-3--formulários-e-múltiplos-registros-formsets)
4. [Fase 4 — Views, contexto e consultas](#fase-4--views-contexto-e-consultas)
5. [Fase 5 — Rotas, parâmetros e identificadores de URL](#fase-5--rotas-parâmetros-e-identificadores-de-url)
6. [Fase 6 — Templates e testes de apresentação](#fase-6--templates-e-testes-de-apresentação)
7. [Fase 7 — Produção e backup de dados](#fase-7--produção-e-backup-de-dados)

### Parte 2 — Docker

8. [Anotações de Docker](#anotações-de-docker)

### Consulta direta

9. [Resumo rápido](#resumo-rápido)

---

## Fase 1 — Planejamento e estrutura de uma funcionalidade CRUD

### 1) Construção de uma funcionalidade CRUD em Django

#### O que é?

CRUD é o conjunto de operações para criar, consultar, atualizar e excluir registros. Em Django, uma funcionalidade CRUD normalmente combina modelo, formulário, views, URLs, templates e testes.

#### Como funciona?

A ordem mais segura para construir uma feature de CRUD em Django é:

1. Definir o modelo.
2. Validar campos e regras de negócio.
3. Criar o formulário.
4. Implementar as views.
5. Configurar as URLs.
6. Criar os templates.
7. Adicionar testes.
8. Revisar segurança e produção.

Em uma aplicação real, esse processo normalmente se repete para cada recurso novo: clientes, produtos, pedidos, usuários, pagamentos, etc.

#### Cuidados

Cada etapa deve refletir as regras do domínio. O formulário não deve ser a única camada de validação, e operações que alteram vários registros devem considerar o uso de transações.

---

### 2) Estrutura de um CRUD em Django

#### O que é?

Uma estrutura de CRUD organiza as responsabilidades da aplicação entre modelos, formulários, views, URLs, templates e testes. Essa separação facilita a manutenção e evita concentrar toda a lógica em uma única view.

#### Como funciona?

A melhor estrutura é seguir o padrão do Django com:

- `ModelForm` para entrada de dados
- `ListView` para listagem
- `CreateView` para cadastro
- `UpdateView` para edição
- `DeleteView` para exclusão
- templates separados para cada etapa
- URLs organizadas por recurso

Estrutura sugerida:

```python
class EntityForm(forms.ModelForm):
    class Meta:
        model = Entity
        fields = ["name", "description", "status"]
```

A vantagem dessa abordagem é que ela funciona bem para qualquer domínio: clientes, produtos, campanhas, usuários, categorias etc.

#### Quando usar?

Use essa estrutura para recursos que possuem operações bem definidas de cadastro, consulta, edição e exclusão. Para fluxos que não seguem esse padrão, avalie uma implementação específica em vez de forçar todas as operações a parecerem um CRUD.

#### Limitações

O padrão não define sozinho permissões, regras de negócio, transações ou integrações externas. Esses comportamentos precisam ser projetados de acordo com o domínio.

---

### 3) Qual seria a abordagem recomendada para o CRUD completo?

Resposta:

A sequência mais segura é:

1. `ModelForm`
2. `ListView`
3. `CreateView`
4. `UpdateView`
5. `DeleteView`
6. `urls.py`
7. templates
8. testes de CRUD

Esse padrão é o mais comum e o mais eficiente para qualquer recurso em Django, como clientes, categorias, produtos, pedidos ou usuários.

---

### 4) O que é o próximo passo mais concreto?

Resposta:

Depois de definir o modelo, o próximo passo prático geralmente é:

- criar o `forms.py`
- criar as views
- criar `urls.py`
- criar os templates
- ajustar as rotas do projeto
- testar o fluxo principal

Esse é o caminho mais direto para transformar um modelo em uma funcionalidade real para o usuário.

---

## Fase 2 — Modelos e regras de consistência

### 5) Validação e regras de consistência nos modelos

#### O que é?

Validação é o conjunto de regras que impede que dados inválidos ou incoerentes sejam aceitos pela aplicação. No Django, parte dessas regras pode ser declarada no modelo por meio de campos, validadores e do método `clean()`.

#### Como funciona?

Sim. Um modelo em Django deve conter regras de consistência, não apenas campos. Entre as boas práticas estão:

- `unique=True` para identificadores únicos
- validação de campos numéricos e de texto
- `clean()` para regras mais específicas
- regex para padrões esperados
- mensagens de erro claras

Essas validações ajudam a evitar inconsistências no banco e muitas vezes reduzem a necessidade de lógica duplicada em views e formulários.

#### Quando usar?

Use validadores de campo para regras simples e reutilizáveis. Use `clean()` para regras que dependem de mais de um campo ou de uma condição específica do modelo.

#### Limitações e cuidados

Validação de modelo não substitui restrições do banco, permissões ou validação de entrada no formulário. Regras críticas de unicidade e integridade devem ser protegidas também no banco sempre que possível.

---

## Fase 3 — Formulários e múltiplos registros (`Formsets`)

### 6) Formsets no Django

#### O que é?

Um `formset` é uma coleção de vários formulários do mesmo tipo, tratada pelo Django como uma única unidade. Ele é útil quando uma tela precisa permitir o cadastro ou a edição de várias ocorrências ao mesmo tempo.

Por exemplo, uma entidade principal pode possuir vários itens relacionados. Para o usuário, os dados podem aparecer em uma única tela e ser enviados por um único formulário HTML, enquanto o backend recebe e valida o formulário principal e as várias linhas relacionadas.

#### Quando usar?

Use `formset` quando:

- vários registros possuem a mesma estrutura;
- esses registros precisam ser incluídos ou editados na mesma tela;
- os registros podem ser tratados como uma coleção;
- o usuário precisa adicionar ou remover linhas dinamicamente.

Não é necessário usar formset quando a tela possui apenas um formulário independente ou quando os registros devem ser criados em etapas separadas.

#### `formset` comum e `inlineformset_factory`

Um formset comum agrupa formulários sem necessariamente conhecer um objeto pai. Já o `inlineformset_factory` é apropriado quando o modelo secundário possui uma relação `ForeignKey` com o modelo principal.

Exemplo genérico:

```python
from django.forms import inlineformset_factory

ItemFormSet = inlineformset_factory(
    Parent,
    Item,
    form=ItemForm,
    extra=1,
    can_delete=True,
)
```

Nesse caso:

- `Parent` é o modelo principal;
- `Item` é o modelo relacionado;
- `form` define os campos de cada linha;
- `extra=1` exibe uma linha vazia inicialmente;
- `can_delete=True` permite marcar registros para exclusão.

#### Como renderizar no template?

O formulário pode ser único para o usuário, mas cada formset precisa renderizar seu próprio `management_form`:

```html
<form method="post">
    {% csrf_token %}

    {{ parent_form.as_p }}

    {{ item_formset.management_form }}
    {% for form in item_formset %}
        {{ form.as_p }}
    {% endfor %}

    <button type="submit">Salvar</button>
</form>
```

O `management_form` é obrigatório. Ele contém informações como `TOTAL_FORMS` e `INITIAL_FORMS`, usadas pelo Django para saber quantas linhas foram enviadas e quantas já existiam.

#### Como processar no backend?

Na criação, valide o formulário principal e o formset. Depois de salvar o objeto principal, atribua-o como `instance` do formset:

```python
from django.db import transaction

@transaction.atomic
def post(self, request):
    parent_form = ParentForm(request.POST)
    item_formset = ItemFormSet(request.POST, prefix="items")

    if parent_form.is_valid() and item_formset.is_valid():
        parent = parent_form.save()

        item_formset.instance = parent
        item_formset.save()

        return redirect("parent_detail", pk=parent.pk)

    return render(
        request,
        "app/parent_form.html",
        {
            "parent_form": parent_form,
            "item_formset": item_formset,
        },
    )
```

O `transaction.atomic` faz com que as alterações sejam confirmadas juntas. Se o formulário principal ou alguma linha for inválida, nada deve ser salvo parcialmente.

Na edição, passe a instância existente tanto para o formulário principal quanto para o formset:

```python
parent_form = ParentForm(request.POST or None, instance=parent)
item_formset = ItemFormSet(
    request.POST or None,
    instance=parent,
    prefix="items",
)
```

#### Como adicionar linhas com JavaScript?

O JavaScript pode clonar uma linha vazia, mas precisa atualizar o índice dos campos e o `TOTAL_FORMS` do formset. Por exemplo, os nomes dos campos podem ser:

```text
items-0-name
items-1-name
items-2-name
```

Ao adicionar uma linha, o índice deve ser incrementado e o `TOTAL_FORMS` também. Ao remover uma linha que já foi salva, prefira marcar o campo `DELETE` gerado por `can_delete=True` em vez de apagar apenas o HTML.

O JavaScript melhora a experiência, mas não substitui a validação do Django. O backend deve sempre validar os dados novamente.

#### Cuidados importantes

- Use um `prefix` diferente para cada formset na mesma página.
- Renderize o `management_form` de cada formset.
- Valide o formulário principal e todos os formsets antes de salvar.
- Use `transaction.atomic` para evitar gravações parciais.
- Se for necessário exigir uma quantidade mínima de linhas, configure `min_num` e `validate_min=True`.
- Calcule no backend qualquer valor derivado ou regra de negócio importante.

Em resumo, o formset é a solução do Django para representar várias linhas de dados em uma única operação. Ele permite que o usuário trabalhe com uma coleção de registros em uma só tela, enquanto o backend mantém a validação e a persistência organizadas.

---

## Fase 4 — Views, contexto e consultas

### 7) Generic Views do Django

#### O que é uma generic view?

Uma generic view é uma classe pronta do Django que implementa um fluxo comum de uma aplicação web. Ela fornece comportamentos reutilizáveis para tarefas como buscar objetos, exibir templates, processar formulários, salvar dados, excluir registros e redirecionar o usuário.

Em vez de escrever manualmente toda a lógica de uma view, você herda de uma classe genérica e configura atributos como `model`, `form_class`, `template_name` e `success_url`. Quando necessário, pode sobrescrever métodos como `get_queryset()`, `get_context_data()` e `form_valid()` para adaptar o comportamento.

Generic views não são uma alternativa ao `ModelForm`, ao modelo ou às regras de negócio. Elas organizam o fluxo HTTP e reduzem código repetitivo, enquanto a validação e as regras específicas continuam sendo responsabilidade da aplicação.

#### Quais são as mais usadas?

As generic views mais usadas em CRUDs são:

- `ListView`: lista vários objetos;
- `DetailView`: exibe os detalhes de um objeto;
- `CreateView`: cria um novo objeto;
- `UpdateView`: edita um objeto existente;
- `DeleteView`: exclui um objeto.

#### `ListView`

Use `ListView` quando a página precisa exibir uma coleção de objetos, como clientes, produtos ou pedidos.

```python
from django.views.generic import ListView

class ItemListView(ListView):
    model = Item
    template_name = "items/item_list.html"
    context_object_name = "items"
    paginate_by = 20
```

Por padrão, a view busca os objetos de `Item` e envia a coleção para o template. `get_queryset()` pode ser sobrescrito para adicionar busca, filtros ou ordenação.

#### `DetailView`

Use `DetailView` quando a página deve mostrar um único objeto, normalmente identificado pelo `pk` ou por outro campo da URL.

```python
from django.views.generic import DetailView

class ItemDetailView(DetailView):
    model = Item
    template_name = "items/item_detail.html"
    context_object_name = "item"
```

Uma rota compatível seria:

```python
path("<int:pk>/", ItemDetailView.as_view(), name="item_detail")
```

Se o objeto não existir, o Django responde com erro `404`.

#### `CreateView`

Use `CreateView` para cadastrar um novo objeto a partir de um `ModelForm`.

```python
from django.urls import reverse_lazy
from django.views.generic import CreateView

class ItemCreateView(CreateView):
    model = Item
    form_class = ItemForm
    template_name = "items/item_form.html"
    success_url = reverse_lazy("item_list")
```

Depois de um envio válido, o objeto é salvo e o usuário é redirecionado para `success_url`. Se for necessário executar lógica adicional, sobrescreva `form_valid()` com cuidado.

#### `UpdateView`

Use `UpdateView` para editar um objeto que já existe.

```python
from django.urls import reverse_lazy
from django.views.generic import UpdateView

class ItemUpdateView(UpdateView):
    model = Item
    form_class = ItemForm
    template_name = "items/item_form.html"
    success_url = reverse_lazy("item_list")
```

A rota normalmente recebe o identificador do objeto:

```python
path("<int:pk>/editar/", ItemUpdateView.as_view(), name="item_update")
```

O mesmo template pode ser usado para criação e edição, desde que trate corretamente os textos e links de cada situação.

#### `DeleteView`

Use `DeleteView` para excluir um objeto depois de uma confirmação explícita do usuário.

```python
from django.urls import reverse_lazy
from django.views.generic import DeleteView

class ItemDeleteView(DeleteView):
    model = Item
    template_name = "items/item_confirm_delete.html"
    success_url = reverse_lazy("item_list")
```

O template deve apresentar uma confirmação e usar um formulário `POST`. Exclusões não devem ser realizadas por links `GET`, pois isso facilita ações acidentais e problemas de segurança.

#### Quando usar generic views?

Prefira generic views quando:

- o fluxo segue o CRUD comum do Django;
- a view precisa de pouca lógica específica;
- o projeto se beneficia de convenções padronizadas;
- você quer reduzir código repetitivo;
- os formulários e templates podem seguir a estrutura esperada pelo Django.

Elas são especialmente úteis em cadastros administrativos e telas simples de listagem, consulta, criação, edição e exclusão.

#### Limitações

Generic views não resolvem automaticamente regras de negócio complexas. Elas podem ficar inadequadas quando:

- uma operação combina vários formulários ou formsets;
- é necessário executar várias gravações em uma transação personalizada;
- existem permissões diferentes para cada etapa;
- o fluxo possui muitas etapas ou decisões condicionais;
- a consulta exige regras muito específicas;
- a resposta não é uma página HTML tradicional, como uma API JSON.

Nesses casos, ainda é possível sobrescrever métodos como `get_queryset()`, `get_context_data()`, `form_valid()` e `form_invalid()`. Porém, se a classe começar a acumular muitas exceções ao comportamento padrão, uma view customizada ou uma camada de serviço pode ser mais clara.

#### Cuidados importantes

- Defina `template_name` explicitamente quando o caminho padrão não for desejado.
- Defina `context_object_name` para deixar o template mais legível.
- Use `reverse_lazy()` em atributos de classe, como `success_url`.
- Restrinja o `get_queryset()` para impedir acesso a objetos que o usuário não pode consultar.
- Use `LoginRequiredMixin` e outras verificações de permissão quando necessário.
- Para `DeleteView`, exija confirmação via `POST`.
- Teste tanto o caminho de sucesso quanto os erros de formulário, `404` e permissões.

Em resumo, generic views são uma boa escolha para CRUDs previsíveis e convencionais. Elas economizam código, mas não substituem a modelagem das regras de negócio. Quanto mais específico e complexo for o fluxo, mais importante se torna avaliar uma implementação customizada.

---

### 8) `ListView`: listagem de objetos

#### O que é?

`ListView` é uma generic view do Django usada para buscar e exibir uma coleção de objetos em um template.

#### Como funciona?

`ListView` é a view padrão do Django para listar objetos de um modelo.

Exemplo:

```python
class ItemListView(ListView):
    model = Item
    template_name = "items/item_list.html"
    context_object_name = "items"
```

Essa view busca os objetos do modelo e os entrega para o template. Em um sistema real, ela costuma servir como página principal de listagem, com filtros, paginação e ordenação.

#### Quando usar?

Use `ListView` quando a tela precisa apresentar vários registros e o fluxo de consulta puder seguir as convenções do Django.

#### Limitações e cuidados

`ListView` não define automaticamente busca, filtros, permissões ou paginação da forma desejada. Essas regras devem ser configuradas, normalmente com `get_queryset()`, `paginate_by` e verificações de acesso.

---

### 9) Para que serve `context_object_name`?

Resposta:

`context_object_name` define o nome da variável que será enviada para o template.

Exemplo:

```python
class ItemListView(ListView):
    model = Item
    template_name = "items/item_list.html"
    context_object_name = "items"
```

Isso faz com que o template receba:

```html
{% for item in items %}
```

em vez do padrão genérico:

```html
{% for item in object_list %}
```

Ele serve para deixar o código mais legível, mais semântico e mais fácil de manter em aplicações maiores.

---

### 10) Posso passar mais de um objeto nessa variável?

Resposta:

Não diretamente. `context_object_name` nomeia apenas o objeto principal da view.

Para passar múltiplos valores para o template, use `get_context_data()`.

Exemplo:

```python
class ItemListView(ListView):
    model = Item
    template_name = "items/item_list.html"
    context_object_name = "items"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["total_itens"] = self.model.objects.count()
        context["mensagem"] = "Lista de itens"
        return context
```

No template:

```html
<p>Total: {{ total_itens }}</p>
<p>{{ mensagem }}</p>
{% for item in items %}
  {{ item.name }}
{% endfor %}
```

Essa é a prática recomendada quando a view precisa enviar tanto a lista principal quanto dados complementares.

---

### 11) Como usar `get_queryset()` para busca?

Resposta:

`get_queryset()` permite personalizar a lista antes de enviar para o template.

Exemplo:

```python
class ItemListView(ListView):
    model = Item
    template_name = "items/item_list.html"
    context_object_name = "items"

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.GET.get("q")
        if search:
            qs = qs.filter(name__icontains=search) | qs.filter(code__icontains=search)
        return qs
```

Isso é útil para aplicações com busca por texto, filtros combinados, ordenação e páginas de listagem mais dinâmicas.

---

### 12) Para que serve `|` em `qs = qs.filter(name__icontains=search) | qs.filter(cpf_cnpj__icontains=search)`?

Resposta:

No Django, `|` entre querysets representa uma operação de união com `OR`.

A expressão:

```python
qs.filter(name__icontains=search) | qs.filter(cpf_cnpj__icontains=search)
```

significa:

- retorne registros cujo campo `name` contém o termo;
- ou cujo campo `cpf_cnpj` contém o termo.

É uma forma simples de combinar duas condições em uma busca flexível. Em termos práticos, ao fazer busca por nome ou documento, esse operador é muito útil.

Em contraste, se você quiser combinar as condições com `AND`, usa múltiplos filtros na mesma chamada:

```python
qs.filter(name__icontains=search, cpf_cnpj__icontains=search)
```

A escolha entre `AND` e `OR` depende do tipo de busca necessária.

---

## Fase 5 — Rotas, parâmetros e identificadores de URL

### 13) Como funcionam as URLs no Django?

Resposta:

O parâmetro `name` dá um nome simbólico para a rota. Ele permite identificar a URL em templates, redirecionamentos e chamadas com `reverse()`.

No exemplo:

```python
path("", ItemListView.as_view(), name="item_list")
```

significa:

- a rota vazia dessa app;
- renderiza a view `ItemListView`;
- e recebe o nome `item_list`.

Esse nome é usado em templates assim:

```html
<a href="{% url 'item_list' %}">Lista de itens</a>
```

em vez de escrever o caminho fixo `/itens/` manualmente.

Essa prática é importante porque deixa a aplicação mais flexível: se a URL mudar, o restante do sistema continua funcionando.

Também pode ser usado em Python:

```python
from django.shortcuts import redirect

return redirect("item_list")
```

Em resumo, `name` é um identificador da rota, e serve para reutilizar a URL sem depender do texto literal do endereço.

#### Como recuperar argumentos do caminho?

Argumentos do caminho fazem parte da própria rota e normalmente identificam um recurso. Declare o argumento em `urls.py` usando um conversor de rota:

```python
from django.urls import path
from .views import item_detail

urlpatterns = [
    path("itens/<int:pk>/", item_detail, name="item_detail"),
]
```

Para uma URL como `/itens/42/`, o Django converte `42` para inteiro e envia o valor para a view.

Em uma view baseada em função, receba o argumento como parâmetro:

```python
from django.shortcuts import get_object_or_404, render

def item_detail(request, pk):
    item = get_object_or_404(Item, pk=pk)
    return render(request, "items/item_detail.html", {"item": item})
```

Em uma view baseada em classe, o argumento fica disponível em `self.kwargs`:

```python
class ItemDetailView(DetailView):
    model = Item

    def get_queryset(self):
        item_id = self.kwargs["pk"]
        return Item.objects.filter(pk=item_id)
```

#### Como recuperar query parameters?

Query parameters aparecem depois de `?` e geralmente representam filtros, buscas, paginação ou opções da página. Use `request.GET.get()`:

```python
def item_list(request):
    search = request.GET.get("q")
    status = request.GET.get("status")

    return render(
        request,
        "items/item_list.html",
        {"search": search, "status": status},
    )
```

Para uma URL como `/itens/?q=notebook&status=ativo`, os valores serão `"notebook"` e `"ativo"`.

Use um valor padrão quando o parâmetro for opcional:

```python
page = request.GET.get("page", "1")
```

Quando o mesmo nome puder aparecer várias vezes, use `getlist()`:

```text
/itens/?categoria=1&categoria=2
```

```python
categories = request.GET.getlist("categoria")
```

Nesse caso, `categories` será uma lista com os valores recebidos.

#### Como usar os dois juntos?

Uma URL pode conter um argumento do caminho e query parameters ao mesmo tempo:

```text
/itens/42/?aba=historico
```

Nesse exemplo, `self.kwargs["pk"]` contém `42` e `self.request.GET.get("aba")` contém `"historico"`.

Use argumentos no caminho quando o valor identifica o recurso principal da página. Use query parameters quando o valor modifica a consulta ou a apresentação sem identificar o recurso, como busca, filtros, ordenação, paginação ou uma aba.

#### Cuidados importantes

- Valide parâmetros obrigatórios antes de usá-los.
- Não confie no valor recebido para autorizar acesso a um objeto.
- Restrinja o `get_queryset()` conforme o usuário autenticado.
- Use conversores de rota, como `<int:pk>`, para rejeitar formatos inválidos cedo.
- Lembre-se de que valores de `request.GET` são strings e podem precisar de conversão.
- Use `getlist()` quando um filtro puder receber múltiplos valores.

---

### 14) Identificadores de objetos nas URLs

#### O que é?

Um identificador de URL é o valor usado para localizar um objeto específico em uma rota. As opções mais comuns são `pk`, `slug` e `uuid`.

#### Como funciona?

Além do `pk` (primary key), você pode usar outros campos na URL, desde que eles sejam únicos e estáveis. Os mais comuns são:

- `pk`: chave primária numérica padrão do Django
- `slug`: texto curto e amigável para a URL
- `uuid`: identificador aleatório e mais difícil de adivinhar
- e-mail, código interno ou outra chave de negócio

#### `pk`

O `pk` é o identificador padrão do Django. Ele aparece em rotas como:

```python
path("<int:pk>/", ItemDetailView.as_view(), name="item_detail")
```

Esse padrão produz URLs como:

```text
/itens/1/
/itens/42/
```

Vantagens:

- simples de usar
- padrão do Django
- fácil de implementar
- não exige campos extras

Desvantagens:

- expõe o identificador interno do registro
- pode ser previsível

Para a maioria dos sistemas internos, `pk` é a melhor opção por simplicidade e padronização.

#### `slug`

Um `slug` é um texto amigável para a URL, como:

```text
/itens/curso-python-basico/
```

Exemplo:

```python
path("<slug:slug>/", ItemDetailView.as_view(), name="item_detail")
```

Vantagens:

- URLs mais legíveis
- melhor UX
- amigável para SEO

Desvantagens:

- exige um campo `slug`
- precisa ser único e bem gerenciado

#### `uuid`

Um `UUID` é um identificador aleatório, normalmente usado em sistemas mais robustos. Exemplo:

```python
path("<uuid:uuid>/", ItemDetailView.as_view(), name="item_detail")
```

Vantagens:

- difícil de adivinhar
- mais seguro para dados sensíveis
- evita sequências previsíveis

Desvantagens:

- exige um campo adicional
- URLs menos amigáveis
- mais complexo de manipular na prática

#### Quando usar cada opção?

A resposta mais prática é:

- para CRUD simples: `pk`
- para maior privacidade: `uuid`
- para URLs amigáveis: `slug`

Em desenvolvimento web geral, `pk` continua sendo a escolha mais segura em termos de simplicidade, compatibilidade e manutenção.

#### Recomendação prática

Se o projeto ainda está em evolução e o objetivo é manter a implementação simples, o mais comum é usar:

```python
path("<int:pk>/", ItemDetailView.as_view(), name="item_detail")
```

Isso funciona bem em quase qualquer aplicação Django e reduz a chance de erros de implementação.

#### Limitações e cuidados

Nenhum identificador substitui autorização. Mesmo que a URL use `uuid` ou `slug`, a view ainda deve verificar se o usuário pode acessar aquele objeto. Identificadores difíceis de adivinhar reduzem exposição, mas não devem ser tratados como mecanismo de permissão.

---

## Fase 6 — Templates e testes de apresentação

### 15) Elaboração de templates no Django

#### O que é um template?

Um template é um arquivo que combina HTML com a linguagem de templates do Django. Ele define como os dados recebidos da view serão apresentados ao usuário.

A view deve preparar os dados e controlar o fluxo da requisição. O template deve organizar a apresentação desses dados. Essa separação evita colocar regras de negócio, consultas ao banco ou lógica complexa dentro do HTML.

#### Quando usar?

Use templates quando a aplicação precisa gerar páginas HTML no servidor, como:

- listas de registros;
- páginas de detalhes;
- formulários;
- telas de confirmação;
- mensagens de sucesso ou erro;
- layouts compartilhados entre várias páginas.

Se a aplicação fornecer apenas dados para outro cliente, como um aplicativo mobile ou frontend separado, uma API pode ser mais adequada do que templates renderizados pelo Django.

#### Como organizar os arquivos?

Uma organização comum é manter os templates dentro de cada aplicação, usando uma pasta com o nome da app para evitar conflitos:

```text
app/
    templates/
        app/
            base.html
            item_list.html
            item_detail.html
            item_form.html
            item_confirm_delete.html
            partials/
                item_row.html
```

Com `APP_DIRS = True`, o Django procura templates dentro das pastas `templates` das aplicações instaladas.

Também é possível configurar uma pasta global no arquivo de configurações:

```python
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
    },
]
```

Uma pasta global pode ser útil para layouts, componentes e páginas compartilhadas. Templates específicos de uma app devem continuar próximos do código que os utiliza.

#### Como uma view envia dados?

A view envia dados para o template por meio do contexto:

```python
from django.shortcuts import render

def item_list(request):
    items = Item.objects.all()
    return render(
        request,
        "items/item_list.html",
        {"items": items},
    )
```

O template pode acessar a variável recebida:

```html
<h1>Itens</h1>

{% for item in items %}
    <p>{{ item.name }}</p>
{% empty %}
    <p>Nenhum item encontrado.</p>
{% endfor %}
```

Use nomes de contexto claros e consistentes. O template deve receber os dados já preparados, em vez de precisar descobrir como consultar ou transformar informações.

#### Como funciona a herança de templates?

A herança permite definir um layout base e reutilizá-lo em várias páginas. O arquivo base contém a estrutura comum:

```html
{% load static %}
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{% block title %}Aplicação{% endblock %}</title>
    <link rel="stylesheet" href="{% static 'css/site.css' %}">
</head>
<body>
    <header>
        {% block header %}{% endblock %}
    </header>

    <main>
        {% block content %}{% endblock %}
    </main>
</body>
</html>
```

Uma página filha estende o layout e preenche seus blocos:

```html
{% extends "items/base.html" %}

{% block title %}Lista de itens{% endblock %}

{% block content %}
    <h1>Itens</h1>
{% endblock %}
```

Use uma hierarquia de layouts quando existirem variações, por exemplo, um `base.html` geral e um layout específico para a área administrativa.

#### Como usar tags e filtros?

Tags controlam estruturas do template. As mais comuns são:

```html
{% if item.is_active %}
    <span>Ativo</span>
{% else %}
    <span>Inativo</span>
{% endif %}

{% for item in items %}
    {{ forloop.counter }} - {{ item.name }}
{% endfor %}
```

Filtros transformam ou formatam valores:

```html
{{ item.name|default:"Sem nome" }}
{{ item.created_at|date:"d/m/Y" }}
{{ description|truncatewords:20 }}
```

Use filtros para pequenas transformações de apresentação. Se a transformação for complexa ou reutilizada em vários lugares, prepare o valor na view, no formulário, no modelo ou em um componente apropriado.

#### Como renderizar formulários?

Um formulário HTML deve usar o método HTTP adequado e incluir proteção CSRF:

```html
<form method="post">
    {% csrf_token %}

    {{ form.non_field_errors }}

    {% for field in form %}
        <div>
            {{ field.label_tag }}
            {{ field }}
            {{ field.errors }}
            {% if field.help_text %}
                <small>{{ field.help_text }}</small>
            {% endif %}
        </div>
    {% endfor %}

    <button type="submit">Salvar</button>
</form>
```

`{{ form.as_p }}` é útil para protótipos e exemplos rápidos, mas a renderização campo a campo oferece mais controle sobre classes CSS, mensagens, acessibilidade e organização visual.

Para um `formset`, renderize também o `management_form`:

```html
{{ item_formset.management_form }}

{% for form in item_formset %}
    {{ form.as_p }}
{% endfor %}
```

Sem o `management_form`, o Django não consegue identificar corretamente a quantidade de formulários enviados.

#### Como reutilizar trechos?

Use `include` para extrair partes repetidas:

```html
{% include "items/partials/item_row.html" with item=item %}
```

Isso é útil para linhas de tabela, mensagens, menus e componentes simples. Use `with` para deixar explícito quais dados o trecho recebe.

Para mostrar conteúdo opcional, use:

```html
{% include "shared/messages.html" only %}
```

O `only` impede que o trecho receba variáveis do contexto por acidente. Isso torna a dependência do componente mais clara.

#### Como exibir mensagens?

Se o sistema usa o framework de mensagens do Django, a base pode exibir as mensagens disponíveis:

```html
{% if messages %}
    {% for message in messages %}
        <div class="message message-{{ message.tags }}">
            {{ message }}
        </div>
    {% endfor %}
{% endif %}
```

As mensagens devem informar o resultado de uma ação com clareza. O texto da ação e o texto da confirmação devem usar o mesmo vocabulário, como "Salvar" e "Salvo".

#### Como usar arquivos estáticos?

Carregue a biblioteca de arquivos estáticos no início do template:

```html
{% load static %}

<link rel="stylesheet" href="{% static 'css/site.css' %}">
<script src="{% static 'js/site.js' %}" defer></script>
<img src="{% static 'images/logo.svg' %}" alt="Nome da aplicação">
```

Em desenvolvimento, o Django pode servir esses arquivos conforme a configuração do projeto. Em produção, eles devem ser coletados e servidos por uma configuração apropriada de servidor ou CDN (veja a [Fase 7](#72-whitenoise--arquivos-estáticos-sem-servidor-extra)).

#### Como criar links e formulários corretamente?

Use o nome da URL em vez de escrever caminhos fixos:

```html
<a href="{% url 'item_list' %}">Itens</a>
<a href="{% url 'item_detail' pk=item.pk %}">Ver item</a>
```

Para ações que alteram dados, use `POST`:

```html
<form method="post" action="{% url 'item_delete' pk=item.pk %}">
    {% csrf_token %}
    <button type="submit">Excluir</button>
</form>
```

Não use links `GET` para excluir, confirmar ou alterar registros. `GET` deve ser usado para consultar recursos sem produzir efeitos colaterais.

#### Segurança em templates

O Django escapa automaticamente variáveis inseridas no HTML. Isso reduz o risco de injeção de HTML e scripts, mas não elimina a necessidade de cuidado.

Evite usar `safe` ou `mark_safe` sem ter certeza de que o conteúdo foi validado e sanitizado:

```html
{{ user_input|safe }}
```

Esse filtro pode permitir XSS (cross-site scripting), caso o valor venha de uma fonte controlada pelo usuário. Também mantenha `{% csrf_token %}` em todos os formulários que usam `POST`, `PUT` ou `DELETE` por meio de uma submissão HTML.

#### Acessibilidade e experiência do usuário

Um template funcional também precisa ser compreensível e navegável:

- associe cada campo ao seu `label`;
- forneça `alt` descritivo para imagens relevantes;
- mantenha uma ordem lógica de headings;
- use elementos HTML semânticos;
- exiba erros próximos ao campo correspondente;
- preserve foco visível para navegação por teclado;
- não dependa apenas de cor para comunicar estados;
- use textos claros nos botões e links.

O HTML deve continuar utilizável sem JavaScript sempre que o fluxo principal permitir. JavaScript pode melhorar a interação, mas a validação e a segurança devem continuar no backend.

#### O que não colocar no template?

Evite colocar no template:

- consultas ao banco;
- regras de negócio;
- cálculos financeiros importantes;
- decisões de autorização;
- manipulação complexa de dados;
- chamadas para serviços externos.

Essas responsabilidades pertencem às views, modelos, formulários ou camadas de serviço. O template deve se concentrar na apresentação.

#### Limitações e cuidados

Templates são adequados para páginas HTML renderizadas pelo servidor, mas não substituem uma API ou um framework de frontend quando a interface exige estado complexo no cliente e interações altamente dinâmicas.

Também é importante evitar dois extremos: duplicar grandes blocos de HTML em várias páginas ou criar uma fragmentação excessiva em muitos includes difíceis de rastrear. Extraia componentes quando houver repetição real e mantenha cada trecho com uma responsabilidade clara.

#### Como testar templates?

Os testes devem verificar tanto a resposta HTTP quanto o conteúdo essencial da página:

```python
response = self.client.get("/itens/")

self.assertEqual(response.status_code, 200)
self.assertTemplateUsed(response, "items/item_list.html")
self.assertContains(response, "Lista de itens")
```

Também teste formulários inválidos, mensagens, estados vazios, paginação, permissões e respostas `404` quando esses comportamentos fizerem parte da página.

Em resumo, um bom template separa apresentação de regras de negócio, reutiliza layouts e componentes, usa corretamente contexto, formulários, URLs e arquivos estáticos, e mantém segurança, acessibilidade e responsividade desde o início.

---

## Fase 7 — Produção e backup de dados

### 16) Bibliotecas e ferramentas para rodar Django em produção com Docker

Quando uma aplicação Django funciona localmente com `python manage.py runserver`, o próprio framework oferece atalhos convenientes para desenvolvimento (como recarregar o código ao salvar e servir arquivos CSS/JS automaticamente). Ao empacotar essa aplicação em um container Docker para uso real (`DJANGO_DEBUG=false`), esses atalhos deixam de ser adequados — ou simplesmente são desligados por segurança.

Por isso, entram em cena algumas ferramentas complementares, cada uma com um papel bem definido.

#### 7.1) Gunicorn — o servidor WSGI de produção

Para entender o **Gunicorn**, visualize o caminho de uma requisição HTTP até o Django:

```text
Navegador  ──HTTP──▶  Gunicorn (servidor WSGI)  ──Python──▶  Django (views/templates)
```

- **O que é WSGI?** É o protocolo padrão do Python que define como um servidor web conversa com uma aplicação Python síncrona. No Django, esse ponto de entrada fica em `wsgi.py` (no projeto, `budget_manager.wsgi:application`).
- **Por que não usar `runserver` em produção?** O `runserver` foi feito apenas para desenvolvimento: não tem endurecimento de segurança para exposição em rede, não lida bem com concorrência real e desperdiça recursos monitorando arquivos.
- **Como o Gunicorn trabalha:** ele sobe processos independentes (**workers**) e, dentro de cada worker, pode abrir **threads** para atender várias requisições simultâneas.

Exemplo usado no `Dockerfile`:

```bash
gunicorn budget_manager.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 2 \
  --threads 4 \
  --timeout 60
```

- `--bind 0.0.0.0:8000`: escuta em todas as interfaces de rede do container na porta `8000` (usando `127.0.0.1`, o Docker não consegue encaminhar tráfego externo para dentro do container).
- `--workers 2 --threads 4`: combina 2 processos com até 4 threads cada — um equilíbrio seguro especialmente com **SQLite**, que aceita apenas uma escrita por vez e funciona melhor com concorrência controlada e `timeout` de conexão configurado no banco.
- `--timeout 60`: dá folga para requisições mais pesadas, como a geração de um PDF, antes de reiniciar um worker travado.

#### 7.2) WhiteNoise — arquivos estáticos sem servidor extra

Em desenvolvimento (`DEBUG=True`), o Django entrega CSS e JavaScript automaticamente. Quando `DEBUG=False`, o Django **para de servir arquivos estáticos por segurança** — sem uma camada para essa função, a aplicação abre sem estilo nem scripts.

Para manter o deploy simples em um único container (sem precisar subir um Nginx separado), o **WhiteNoise** assume esse papel em três etapas:

1. **Coleta no build (`collectstatic`):** durante a construção da imagem Docker, `python manage.py collectstatic --noinput` reúne todos os estáticos das apps e do Django Admin na pasta `STATIC_ROOT` (`/app/staticfiles`).
2. **Compressão (`STORAGES`):** `whitenoise.storage.CompressedStaticFilesStorage` pré-comprime os arquivos (`gzip`/`brotli`) para reduzir o tráfego de rede.
3. **Entrega direta (`WhiteNoiseMiddleware`):** posicionado logo após `SecurityMiddleware` em `MIDDLEWARE`, intercepta requisições para `/static/...` e devolve os arquivos com cabeçalhos de cache, sem passar pelas views do Django.

```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # ... demais middlewares
]

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}
```

**Quando evoluir além do WhiteNoise?** Ele atende muito bem sistemas internos e SaaS de pequeno/médio porte. Quando houver grande volume de mídia pesada ou tráfego muito alto, coloque uma CDN (como Cloudflare ou CloudFront) na frente.

#### 7.3) Bibliotecas nativas de sistema para o WeasyPrint no Docker

Mesmo com `weasyprint` declarado no `pyproject.toml`, o `Dockerfile` precisa instalar alguns pacotes do sistema operacional via `apt-get`. Isso acontece porque o WeasyPrint é um wrapper Python que delega a renderização gráfica de texto, fontes, tabelas e páginas PDF para bibliotecas escritas em C.

Enquanto o computador de desenvolvimento costuma já ter várias dessas libs instaladas, a imagem `python:3.13-slim-bookworm` vem propositalmente mínima (sem bibliotecas gráficas nem fontes):

| Pacote Debian (`apt`) | Papel na geração do PDF |
| :--- | :--- |
| `libpango-1.0-0`, `libpangocairo-1.0-0`, `libpangoft2-1.0-0` | Motor de layout de texto (**Pango**): calcula quebras de linha, espaçamento, alinhamento e desenho de fontes. |
| `libcairo2` | Biblioteca gráfica 2D (**Cairo**): desenha páginas, tabelas, linhas, cores e vetores do PDF. |
| `libgdk-pixbuf-2.0-0` e `shared-mime-info` | Leitura de imagens e identificação de tipos MIME (útil para logos e SVGs no PDF). |
| `libffi8` e `libglib2.0-0` | Ponte FFI (`cffi`) e utilitários C que conectam o Python ao Pango e ao Cairo. |
| `fonts-dejavu-core` e `fonts-liberation` | Conjuntos básicos de fontes tipográficas. Sem fontes no container, o PDF falha ou renderiza texto ilegível. |

**Boas práticas no `Dockerfile`:** usar `--no-install-recommends`, limpar `/var/lib/apt/lists/*` no mesmo passo `RUN` e empregar **build multi-stage** (um estágio `builder` com `uv` para resolver/instalar o `.venv` e um estágio `runtime` que copia apenas o ambiente pronto e roda com usuário não-root).

#### 7.4) Backup consistente de SQLite com a biblioteca padrão do Python

Para manter backups confiáveis do SQLite em produção, não é necessário adicionar nenhuma biblioteca externa — a própria biblioteca padrão do Python (`sqlite3`, `gzip`, `shutil`, `tempfile`) resolve tudo.

Um erro clássico é copiar o arquivo `db.sqlite3` diretamente com `cp` enquanto o servidor está no ar. Se houver uma escrita em andamento (ou transações nos arquivos auxiliares `-wal`/`-shm`), a cópia resultante pode ficar **inconsistente ou corrompida**.

Um fluxo seguro de backup e restauração segue cinco cuidados:

1. **Snapshot online via API nativa (`sqlite3.Connection.backup()`):** copia as páginas do banco respeitando os bloqueios internos do SQLite, produzindo uma cópia íntegra mesmo com usuários ativos.
2. **Verificação de integridade (`PRAGMA quick_check`):** valida o snapshot gerado antes de finalizá-lo e valida qualquer arquivo de backup antes de sobrescrever o banco durante uma restauração.
3. **Compactação e escrita atômica (`gzip` + `os.replace`):** grava em diretório temporário e move atomicamente para o destino final, evitando arquivos incompletos na pasta `./backups`.
4. **Rotação por retenção:** mantém apenas os `N` backups mais recentes (ex.: 14), impedindo o esgotamento de disco.
5. **Persistência correta no Docker:** monte sempre um **diretório em volume** para o banco (ex.: `/app/data/db.sqlite3`), nunca um arquivo `db.sqlite3` isolado, pois o SQLite precisa criar e remover arquivos auxiliares (`-wal`, `-shm`, `-journal`) na mesma pasta.

---

## Anotações de Docker

Esta seção reúne conceitos práticos e comandos do dia a dia para operar e depurar aplicações rodando em containers Docker, separados dos tópicos específicos do Django.

### 1) Como verificar logs de uma aplicação em container

Em vez de salvar logs apenas em arquivos dentro do container (que se perdem quando o container é recriado), a convenção no Docker é enviar tudo para a saída padrão (**`stdout`**) e saída de erro (**`stderr`**). O próprio Docker Engine captura esses fluxos e permite inspecioná-los de fora, sem precisar entrar no container.

#### Com Docker Compose (na pasta do `docker-compose.yml`)

```bash
# Exibir os logs acumulados de todos os serviços
docker compose logs

# Acompanhar todos os serviços em tempo real (Ctrl+C sai sem parar os containers)
docker compose logs -f

# Acompanhar apenas um serviço específico
docker compose logs -f web
docker compose logs -f db-backup
```

#### Com Docker puro (por nome ou ID do container)

```bash
# Descobrir o nome ou ID dos containers em execução
docker ps

# Inspecionar logs de um container específico
docker logs budget-manager-web
docker logs -f budget-manager-backup
```

#### Flags mais úteis para investigar problemas

| Flag | O que faz | Exemplo |
| :--- | :--- | :--- |
| `-f` (`--follow`) | Mantém o terminal aberto acompanhando novas linhas em tempo real. | `docker compose logs -f web` |
| `--tail N` | Mostra apenas as últimas `N` linhas em vez de todo o histórico. | `docker compose logs --tail 100 web` |
| `-t` (`--timestamps`) | Exibe data e hora exatas no início de cada linha. | `docker compose logs -t web` |
| `--since <tempo>` | Filtra apenas logs recentes (ex.: `10m`, `1h` ou data ISO). | `docker compose logs --since 15m web` |

Exemplo combinando as flags mais comuns em produção:

```bash
docker compose logs -f -t --tail 100 web
```

#### Por que `PYTHONUNBUFFERED=1` importa para logs de Python no Docker?

Por padrão, o Python costuma acumular a saída de `print()` e logs em um buffer de memória antes de escrever no `stdout` quando não está conectado a um terminal interativo. Em containers, isso pode atrasar mensagens de erro ou fazê-las sumir se o processo travar. Definir `ENV PYTHONUNBUFFERED=1` no `Dockerfile` força o Python a descarregar cada linha imediatamente, garantindo que tudo apareça na hora em `docker logs`.

---

## Resumo rápido

Guia de consulta direta seguindo a ordem do ciclo de desenvolvimento:

### 1. Planejamento e CRUD
- **Sequência recomendada:** `modelo` → `validação` → `formulário (ModelForm / FormSet)` → `views` → `urls` → `templates` → `testes` → `produção e backup`.
- **Responsabilidades:** cada camada resolve uma parte do fluxo; evite concentrar regras de negócio, consultas e apresentação no mesmo lugar.

### 2. Modelos e consistência
- **Validações no modelo:** use validadores de campo para regras simples e `clean()` para regras que combinam mais de um campo.
- **Integridade no banco:** proteja unicidade e relacionamentos também no banco (`unique`, constraints, `PROTECT`), não apenas no formulário.

### 3. Formulários e Formsets
- **`inlineformset_factory`:** ideal para editar um registro principal e vários itens relacionados (`ForeignKey`) na mesma tela.
- **Obrigatórios no formset:** `prefix` único por formset na página, `{{ formset.management_form }}` no HTML e `@transaction.atomic` ao salvar no backend.
- **Linhas dinâmicas em JS:** incremente índices e `TOTAL_FORMS` ao adicionar; para itens já salvos, marque o campo `DELETE` em vez de apenas remover o HTML.

### 4. Views, contexto e consultas
- **Generic Views:** `ListView` (listar), `DetailView` (detalhar), `CreateView` (criar), `UpdateView` (editar) e `DeleteView` (excluir via `POST`); use `reverse_lazy()` em atributos de classe como `success_url`.
- **`context_object_name`:** define um nome semântico para o objeto principal enviado ao template (ex.: `items` em vez de `object_list`).
- **`get_context_data()`:** adiciona dados complementares ao contexto além do objeto principal.
- **`get_queryset()`:** personaliza busca, filtros, ordenação e isolamento de dados por usuário autenticado.
- **`|` vs. filtros múltiplos:** `|` une querysets com `OR`; múltiplos argumentos em `.filter(...)` combinam condições com `AND`.

### 5. Rotas e URLs
- **`name` em `urls.py`:** dá um identificador simbólico à rota para reutilizar com `{% url %}` e `redirect()` sem depender de caminhos fixos.
- **Caminho vs. query string:** use argumentos no caminho (`<int:pk>`, `self.kwargs`) para identificar o recurso e query parameters (`request.GET.get()` / `getlist()`) para busca, filtros e paginação.
- **Identificadores:** `pk` é a opção padrão e mais prática para CRUDs; `slug` favorece URLs legíveis e SEO; `uuid` reduz previsibilidade — mas **nenhum deles substitui autorização no backend**.

### 6. Templates e testes
- **Organização e reuso:** use herança (`base.html` com `{% extends %}` / `{% block %}`), `{% include ... with ... %}` para trechos repetidos e `{% load static %}` para ativos.
- **Segurança e boas práticas:** nunca coloque consultas ou regras de negócio no template; use `POST` + `{% csrf_token %}` em ações que alteram dados e evite `|safe` em conteúdo do usuário (risco de XSS).
- **Testes:** valide status HTTP, template usado, conteúdo renderizado, erros de formulário, `404` e restrições de acesso.

### 7. Produção e backup
- **`gunicorn`:** servidor WSGI de produção que substitui o `runserver` no container (`--bind 0.0.0.0:8000`, workers e threads adequados ao banco).
- **`whitenoise`:** serve arquivos estáticos coletados por `collectstatic` com compressão quando `DEBUG=False`, dispensando servidor extra em deploys simples.
- **`weasyprint` no Docker:** exige bibliotecas nativas C (`Pango`, `Cairo`, `GDK-Pixbuf`, `libffi`, `GLib`) e fontes instaladas na imagem slim.
- **Backup seguro de SQLite:** use `sqlite3.Connection.backup()` + `PRAGMA quick_check` + escrita atômica (`gzip` + `os.replace`) + rotação, montando sempre um diretório em volume (`/app/data`) em vez de copiar `db.sqlite3` cru com `cp`.

### 8. Docker (operação e logs)
- **Logs no Compose:** `docker compose logs -f <serviço>` acompanha em tempo real sem parar o container (`Ctrl+C` apenas desconecta o terminal).
- **Logs por container:** use `docker ps` + `docker logs -f <nome-ou-id>`.
- **Flags úteis:** `--tail 100` (últimas linhas), `-t` (timestamps) e `--since 15m` (janela recente).
- **`PYTHONUNBUFFERED=1`:** evita buffer na saída do Python, garantindo que erros e mensagens apareçam imediatamente nos logs do container.
