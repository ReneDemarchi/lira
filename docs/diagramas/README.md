# Diagramas — UC01 Manter Projeto, UC02 Gerenciar Membros, UC03 Manter Tarefas

Fontes em PlantUML. Cada diagrama segue o código em `core/` (views, forms, models, permissoes)
e cada caminho tem um teste em `core/tests.py`.

| Arquivo | Diagrama | Decisão / fragmento exigido |
|---|---|---|
| `00_casos_de_uso.puml` | Casos de uso | — |
| `01_UC01_atividades.puml` | Atividades UC01 | operação? · é membro? · é Administrador? · nome confere? |
| `02_UC01_sequencia.puml` | Sequência UC01 | `alt` (criar/editar/excluir, form válido), `break` (404/403), `loop` (etiquetas padrão) |
| `03_UC02_atividades.puml` | Atividades UC02 | ação? · e-mail existe? · já é membro? · último Administrador? · `fork` |
| `04_UC02_sequencia.puml` | Sequência UC02 | `alt` (adicionar/alterar/remover e erros), `break` (404/403) |
| `05_UC03_atividades.puml` | Atividades UC03 | papel permite? · operação? · formulário válido? · confirmou? |
| `06_UC03_sequencia.puml` | Sequência UC03 | `alt`, `opt` (edição, responsável informado), `break` (404/403) |
| `07_classes.puml` | Classes | inclui o novo `Projeto.iniciar()` e os métodos chamados nas sequências |

## Gerar as imagens

Cada `.puml` já tem o `.png` de mesmo nome ao lado. Para regerar depois de editar:

```sh
java -jar plantuml.jar -tpng docs/diagramas/*.puml
```

Também funciona colando o texto em https://www.plantuml.com/plantuml ou com a extensão PlantUML do VS Code.

## Montar o .eap no Enterprise Architect

1. No Project Browser, crie (ou use) o pacote de casos de uso com **UC01**, **UC02** e **UC03**.
2. Para cada caso de uso: botão direito no elemento → **Add → Add Diagram…** (ou *New Child Diagram*)
   → crie um **Activity** e um **Sequence**. Assim os dois diagramas ficam dentro do caso de uso
   e ligados a ele.
3. Abra cada diagrama filho e cole a imagem PNG correspondente (*Edit → Paste Image from Clipboard*),
   ou redesenhe com os elementos nativos do EA seguindo o `.puml`.
4. No diagrama de classes, acrescente `Projeto.iniciar(criador)` e os métodos de `Participacao`,
   dos forms e de `permissoes`/`views` conforme `07_classes.puml`.
5. **File → Save Project As…** → `.eap`.
