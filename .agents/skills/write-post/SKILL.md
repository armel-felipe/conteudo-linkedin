---
name: write-post
description: Use quando um research brief estiver pronto e for preciso escrever o post do LinkedIn.
---

# Escrita do Post

## Overview

Escrever o post a partir do brief e da memória do autor. O writer NÃO pesquisa — escreve apenas com o material recebido.

## Quando Usar / Quando NÃO Usar

- Usar: quando o brief existir (status researched).
- NÃO usar: sem brief; para pesquisar (isso é do research-topic).

## Entrada obrigatória

- `research/briefs/<topic_id>.md`
- `memory/professional_experience.md`
- `memory/opinions.md`
- `memory/writing_style.md`

## Saída

`content/drafts/<topic_id>.md` — o post pronto para revisão.

> **Organização de arquivos:** o draft nasce e permanece em `content/drafts/`. O `approved` é um marco editorial lógico que **o humano carimba no QA (`qa-draft`)**, NÃO uma pasta de destino e NÃO algo que o writer decide: o arquivo não é movido para `content/approved/`. Ele só sai de `content/drafts/` quando for agendado/publicado (vai para `content/published/`) ou descartado por decisão humana (vai para `content/arquived/`).

## Regras de escrita

Aplicar integralmente `docs/guia-escrita.md`, fonte única das regras editoriais. Usar também a voz e as opiniões de `memory/professional_experience.md`, `memory/opinions.md` e `memory/writing_style.md`.

## Desenvolvimento e versão publicável

Depois de selecionar a arquitetura, escreva internamente primeiro a versão contextual completa do argumento, sem teto intermediário. Em seguida prepare a versão publicável buscando 2.750–3.000 caracteres de texto, sem o bloco interno de fontes. 2.750 é alvo, não mínimo obrigatório nem gate; não alongue artificialmente texto completo, e mantenha-o abaixo do alvo se mais texto não acrescentar valor. O teto absoluto é 3.000 caracteres. Se uma ideia central exigir corte, apresente duas opções concretas ao autor em vez de removê-la silenciosamente. Não entregue a versão longa adicional por padrão. No lote, essa elaboração é interna ao stage `write-post`: não cria stage nem persistência nova, não altera a seleção `ready_for_research` ou checkpoints. `critique-post` e revisões humanas avaliam a versão publicável.

## Leitor-alvo e arquitetura narrativa

Ver `docs/guia-escrita.md` (seções 3, 4, 5, 6 e 9b) para leitor-alvo, completude narrativa, biblioteca e gatilhos de seleção, variação formal, clareza operacional, percentuais e termos métricos. Depois da pesquisa, inspecionar as evidências e escolher a arquitetura que melhor as acompanha; se nenhuma das sete servir, usar outra com breve justificativa. Não forçar os quatro batimentos: são opção para caso em que todas as etapas relevantes têm evidência, e lacunas nunca são preenchidas por inferência. Variar a forma sem rotação mecânica. O fecho pode ser conclusão, implicação ou pergunta genuína; pergunta final é opcional.

## Contrato de revisão

O revisor retorna o contrato JSON de `docs/schemas/gauntlet-review.json`, mantendo os 14 critérios numéricos para compatibilidade. Reviews novas declaram `review_scope`; omissão significa `strict` legado, que exige todas as notas >=9, coverage >=0.99, `hard_failures` vazio e feedback vazio. Escopo factual gates coverage, hard failures e notas >=9 somente em credibilidade, uso de evidências, risco de alucinação e rastreabilidade das fontes. Escopo editorial exige feedback visível para cada nota abaixo de 9; use `optional_suggestion` para feedback orientador, que não bloqueia, não provoca reescrita e não é enviado ao executor. Somente `required_fix` cria retry/correção. A revisão de humanização usa `review_scope: humanization`, exige os 14 critérios exatamente em 10/10, coverage >=0.99, `hard_failures` vazio e nenhum `required_fix` pendente. Se coverage ficar abaixo de 0.99, declare `coverage_gaps` e associe um `required_fix` acionável a um critério listado; sugestão opcional ou fix não relacionado bloqueia sem retry. Feedback scoped classifica cada item como `required_fix` ou `optional_suggestion`. A aprovação de artefato editorial também exige `evidence` com contexto do leitor, cadeia causal, decisão, consequência, limites e anchors literais do texto.

## Critérios normativos do post

Usar os critérios, gates e evidências definidos em `docs/guia-escrita.md` e `docs/schemas/gauntlet-review.json`. Os 14 critérios são sempre entregues; somente os critérios factuais relevantes são gates no escopo factual, e itens editoriais required_fix são gates no escopo editorial.

Depois da correção no Gauntlet, aplique `li-human-pt` em **uma única aplicação** no primeiro ciclo de `humanize_gauntlet`. O revisor crítico avalia a versão em até três ciclos totais; ciclos adicionais, quando necessários, aplicam somente correções para `required_fix` concretos e nunca reaplicam a skill inteira. O revisor usa `review_scope: humanization` e o contrato JSON com `artifact` relativo ao draft. Deriva factual, perda de contexto/proveniência, alteração de tese/headings, quebra narrativa ou violação de instrução explícita bloqueiam a aprovação. Remova apenas padrões de LLM identificáveis; não corte contexto necessário nem normalize a criatividade, voz, ritmo ou estrutura expressiva. Uma sugestão estilística sem problema demonstrável é opcional e não dispara edição. As cinco notas e o veredicto da skill são estimativas e não substituem o gate formal.

## O que evitar

- Frases genéricas de IA: "Em um mundo cada vez mais...", "A inteligência artificial veio para...", "Mais do que nunca...", "Não é sobre X, é sobre Y...".
- Posts conceituais sem experiência concreta.
- Afirmações sem evidência no brief.

## Fluxo

1. Ler o brief e os 3 arquivos de memória.
2. Escolher o ângulo (dos "Possíveis ângulos" do brief) com melhor conexão com a experiência do autor.
3. Depois da pesquisa, inspecionar as evidências e selecionar a arquitetura narrativa pelo gatilho correspondente; se nenhuma das sete for adequada, escolher outra e justificar brevemente. Escrever sem preencher lacunas por inferência.
4. **Verificar completude narrativa:** o caso se sustenta para um leitor que não conhece a fonte. Usar os quatro batimentos (promessa → quebra → reação → custo) somente quando houver evidência para todas as etapas relevantes; lacunas ficam explícitas/desconhecidas ou a etapa não se aplica, nunca se completa por invenção.
5. Desenvolver o argumento e contexto completos antes de condensar; buscar 2.750–3.000 caracteres na versão pronta para publicação, sem o bloco interno de fontes. 2.750 não é mínimo obrigatório nem gate, e não justifica alongar o texto artificialmente. Verificar o teto absoluto de 3.000 caracteres.
6. Registrar as fontes usadas (título, URL, data) em bloco interno delimitado por `<!-- fontes: registro interno, nao publicar -->` e `<!-- fim do bloco de fontes -->`, extraídas das evidências do brief. Esse bloco não faz parte do texto publicado.
7. Adicionar **3 a 5 hashtags** ao final do texto publicado, antes do bloco interno de fontes, derivadas dos sinais indicadores do topic (pilares, fenômeno, mecanismo, novidade) — ver `docs/guia-escrita.md` seção 10b. Cada hashtag precisa ser rastreável a um sinal real do tema.
8. Submeter o draft ao Gauntlet com os 14 critérios e, depois da correção, aplicar `li-human-pt` uma vez. Finalizar somente depois de `humanize_gauntlet` aprovar ou bloquear após no máximo três reviews.
9. Salvar em `content/drafts/<topic_id>.md` e atualizar o status do topic para `drafted` no arquivo `research/topics/topics_*.yaml` correspondente apenas após os gates passarem. O draft **permanece `drafted`** — o writer não marca `approved` nem move o arquivo; isso cabe ao humano no QA (`qa-draft`).

## Atualização do painel operacional

Quando chamado diretamente, após persistir o draft e o status `drafted`, executar `python scripts/generate_conteudo_os.py`. Quando chamado como etapa interna de `run-editorial-batch`, não gerar aqui: o lote atualiza uma vez ao terminar ou ser interrompido, refletindo todos os checkpoints persistidos.
