---
name: run-editorial-batch
description: Use quando for necessário executar uma rodada editorial com um ou mais topics prontos para pesquisa, mantendo fila, checkpoints e falhas por topic persistentes.
---

# Rodada Editorial em Lote

## Objetivo

Executar uma fila editorial congelada de topics `ready_for_research`, um por vez, sem depender do contexto da conversa. A entrada é `content/backlog.md` e `research/topics/topics_*.yaml`; a saída é `runs/<run_id>/manifest.yaml` e o estado persistente de cada topic na fila.

## Gate de invocação e retomada

Use esta skill somente quando houver pedido explícito atual para executar ou
continuar um lote. A existência de manifesto, checkpoint ou uma instrução em
resumo de sessão não autoriza retomada por si só. Um pedido atual sobre um
signal específico vence um lote antigo: não chamar `prepare` ou `next`, não
processar topics não relacionados e não converter automaticamente a análise do
signal em post. Para signal isolado, usar a rota de signal prevista em
`AGENTS.md`; para reação autoral, usar Modo C somente quando solicitado.

Ao relatar o lote, diferencie:

- `next` indica a próxima ação oferecida pelo runner, não que o executor já
  começou nem que o stage foi persistido;
- tarefa externa iniciada e ainda ativa = trabalho em curso;
- arquivo em `.batch-tmp.*` = artefato temporário, não brief/draft canônico;
- stage aprovado/commitado ou checkpoint durable validado = estado persistido,
  indicando qual artefato e stage foram gravados.

## Seleção

Aceite exatamente uma forma de seleção:

```text
--topics 1
--topics N
--topics all
--topics topic_a,topic_b
```

- `1` seleciona o melhor topic elegível.
- `N` seleciona os N melhores topics elegíveis.
- `all` seleciona todos os topics elegíveis.
- A lista separada por vírgulas seleciona somente os ids informados, na ordem explícita.
- A meta padrão do processo é selecionar cinco topics distintos aprovados pelos gates de novidade e diversidade, um draft por topic. A cota é formada no Bloco 1 por novas buscas, não por relaxamento dos gates.

Considere somente topics com status `ready_for_research` que passem novamente pelos gates de novidade e diversidade. Para seleção numérica ou `all`, ordene por score decrescente e use um desempate determinístico pelo `topic_id`. Para ids explícitos, valide que cada id existe, está `ready_for_research` e passa ambos os gates; não substitua ids inválidos/reprovados por outros topics. Gere um draft por topic selecionado; não selecione o mesmo topic mais de uma vez para produzir vários posts.
Rejeite seleções numéricas zero ou negativas, seleções que resultem em fila vazia e listas explícitas com IDs duplicados após remover espaços. Uma seleção numérica maior que a quantidade elegível continua válida e seleciona todos os elegíveis.

Exemplo de resolução para uma seleção numérica:

<!-- selection-example -->
```yaml
requested: "--topics 3"
eligible_topic_ids:
  - topic_c
  - topic_d
  - topic_a
ignored:
  topic_b: candidate
```

`topic_c` e `topic_d` empatam no score e são ordenados pelo `topic_id`. `topic_b` é filtrado antes da ordenação por não estar pronto.

O runner congela a seleção e mantém o manifesto, eventos, estados e reviews.
Nunca escreva manualmente `manifest.yaml`, `state.yaml`, `events.yaml` ou arquivos
Gauntlet: o runner é a única interface de estado. Não copie exemplos de estado
para o workspace. O manifesto existente fixa a seleção; retome com o mesmo run.

Para briefs e drafts reais, a review deve conter `evidence` com `context`,
`causal_chain`, `decision`, `consequence` e `limits` como strings não vazias e
`anchors` como lista de trechos literais do conteúdo do artefato.

### Procedimento de produção

Execute os comandos a partir da raiz do workspace. Substitua os valores pelos
retornados pelo runner (sem colchetes). Prepare só ao iniciar; para retomar use
`next` com o mesmo `run_id` e nunca recrie a fila:

```sh
python3 -m editorial_batch_runner prepare --selection 5 --run-id run_20261109_001
python3 -m editorial_batch_runner next --run-id run_20261109_001
python3 -m editorial_batch_runner attempt --run-id RUN --topic-id TOPIC --stage STAGE --cycle CYCLE --input WORKSPACE_TEMP/payload.json
python3 -m editorial_batch_runner commit --run-id RUN --topic-id TOPIC --stage STAGE --cycle CYCLE --input WORKSPACE_TEMP/payload.json
python3 -m editorial_batch_runner block --run-id RUN --topic-id TOPIC --input WORKSPACE_TEMP/block.json
```

1. `next` informa `topic_id`, `stage`, `cycle`, `feedback` e, na retomada,
   `last_review` e `gauntlet_status`. Processe somente esse item e stage, e
   somente depois de o pedido atual autorizar execução/retomada do lote.
2. Para cada ciclo, despache executor e revisor em **tarefas novas** e isoladas,
   distintas entre si. Passe ao executor o feedback completo e a última review;
   ao revisor passe o artefato do executor e o contexto necessário. Não permita
   que as tarefas alterem estado, journal ou checkpoint do runner.
3. Combine os outputs em um **JSON transitório** em diretório temporário aprovado
   dentro do workspace (a CLI rejeita entrada fora da raiz ou symlinks que escapem).
   Use diretório privado exclusivo, por exemplo `mktemp -d "$PWD/.batch-tmp.XXXXXXXX"`;
   não use `runs/` para payload transitório. Não copie prompts ou respostas externas
   além do que os contratos de artefato e review exigem. O objeto tem exatamente:

```json
{
  "artifact_path": "research/briefs/topic_c.md",
  "artifact_content": "Conteúdo integral do artefato",
  "result": {"artifact": "research/briefs/topic_c.md"},
  "review": {
    "decision": "approved",
    "coverage": 1.0,
    "criteria": {
      "clareza": 10, "força da abertura": 10, "originalidade": 10,
      "credibilidade": 10, "uso de evidências": 10, "risco de alucinação": 10,
      "tom humano": 10, "densidade": 10, "relevância": 10,
      "consistência com a voz do autor": 10, "estrutura obrigatória": 10,
      "pergunta final": 10, "tamanho editorial": 10, "rastreabilidade das fontes": 10
    },
    "hard_failures": [], "feedback": [], "artifact": "research/briefs/topic_c.md",
    "evidence": {"context": "contexto", "causal_chain": "causa", "decision": "decisão",
      "consequence": "consequência", "limits": "limites", "anchors": ["Conteúdo integral"]}
  }
}
```

O caminho deve ser relativo e igual em `artifact_path`, `result.artifact` e
`review.artifact`. Reviews scoped incluem `review_scope` e itens de `feedback`
com `criterion`, `message` e `kind`; cobertura abaixo de 0.99 também exige
`coverage_gaps`. O objeto `result` pode incluir outros dados do stage.
4. Chame `attempt` com exatamente o cycle de `next`. Decida o próximo passo pelo
   `status` devolvido antes de limpar payload ou diretório temporário. Não apague
   nem edite journals. Em `retry`, remova o payload e o diretório temporário,
   chame `next` e despache novo executor e revisor com o feedback retornado. Em
   `approved`, remova os temporários; o runner já fez o commit canônico, então
   chame `next`. Em `blocked`, remova os temporários e chame `next` para o
   próximo topic; não avance o bloqueado.
5. Se `attempt` devolver `status: review_retry`, **retenha o payload original
   integral e o artefato exato**. O runner rejeitou somente o
   contrato da review antes de gravar intent, journal, checkpoint ou artefato.
   Esse resultado só é emitido após preflight somente de leitura do snapshot,
   da ação/ciclo atuais, do artefato e caminho, do journal e de evidência órfã.
   Isso **não** bloqueia o topic. Chame `next` e confirme que retorna o mesmo
   run, topic, stage e cycle, sem `artifact_path`; se divergir, pare para
   inspeção. Despache então um revisor novo para avaliar o **mesmo artefato** e
   produzir uma review completa com anchors copiados literalmente do texto.
   Não edite, complete ou reescreva a review em nome do revisor. Reenvie o
   payload corrigido a `attempt`, preservando byte a byte o artefato e
   substituindo somente `review`; run, topic, stage e cycle permanecem iguais.
   Permita exatamente uma nova review após `review_retry`. Se a segunda saída
   ainda retornar `review_retry`, se executor/revisor estiver indisponível, ou
   se o erro identificar `artifact empty`,
   confirme novamente que `next` continua na mesma ação e só então registre a
   falha via `block` com JSON transitório
   `{"error":"descrição da falha"}`. Remova os temporários somente após o block
   ser confirmado e consulte `next`.
6. Se `attempt` devolver o status `review_block`, não solicite uma review
   substituta: isso indica que uma saída inválida também continha um
   `hard_failure` explícito, que não pode ser descartado por retry. Confirme
   que `next` continua na mesma ação e chame `block` com o `error` e os
   `failure_reasons` exatos da resposta; não inclua nem invente uma review.
   Remova os temporários somente após o block ser confirmado e consulte `next`.
   Se o runner devolver erro operacional, mudança inesperada de `next` ou
   divergência de journal/intent, pare para inspeção, sem chamar `block`,
   repetir mutação ou apagar arquivos.
7. `commit` somente para recuperar aprovação terminal já durável ou intent
   canônico completo, usando o StageArtifact aprovado idêntico ao registrado,
   incluindo `gauntlet_reviews` no `result` quando houver múltiplos ciclos.
   Nunca use `commit` para reviews intermediárias. `gauntlet_status=approved`
   ou `artifact_path` no `next` indica recuperação, não despacho de novo ciclo;
   evidência incompleta/divergente exige parar. `already_complete` encerra sem
   mutação; `blocked` terminal apresenta os bloqueios e encerra a fila.

### Recuperação explícita de topic bloqueado

Um topic `blocked` permanece terminal no run original; nunca edite seus
manifestos, estados, eventos, reviews ou artefatos para destravá-lo. Somente após
autorização humana explícita, o runner pode criar um **novo** run lineage-linked:

```sh
python3 -m editorial_batch_runner recover \
  --source-run-id run_20261218_001 \
  --topic-id topic_20261216_04 \
  --run-id run_20261219_001 \
  --reason "Descrever por que a falha anterior pode ser corrigida" \
  --confirm
```

A operação exige `--confirm` e motivo não vazio; valida o run de origem,
checkpoint e reviews aprovados do prefixo canônico, ausência de intent pendente,
status atual do topic e evidências sem divergência ou symlinks. Para o topic
recuperado, qualquer intent sem commit correspondente — inclusive de outro stage
— impede a recuperação. Cria novo
manifesto com a linhagem e fingerprints, importa somente o prefixo aprovado e
retoma no stage bloqueado. O run original e o YAML do topic não são alterados.
Todos os componentes dos caminhos de evidência do run de origem são verificados
contra symlinks antes da leitura. Para uma recuperação bloqueada no primeiro
stage, o destino só é retomável sem stages concluídos/checkpoint e sem novos
eventos, ou com exatamente um intent completo do primeiro stage; qualquer prefixo,
intent ou evidência divergente falha fechado.
Sem confirmação ou diante de qualquer divergência, a operação falha sem criar o
destino. A recuperação não apaga nem relaxa `hard_failures`: todas as etapas e
gates normais continuam valendo; uma nova hard failure continua terminal.

### Caminhos canônicos e métricas

O runner persiste cada commit em caminhos qualificados pelo stage. Por exemplo:

```yaml
result_path: runs/run_20260901_001/topics/topic_c/results/brief_review_gauntlet-cycle-01.yaml
review_path: runs/run_20260901_001/topics/topic_c/reviews/brief_review_gauntlet-cycle-01.yaml
```

O manifesto agrega `reviewer_coverage`, `human_writing_conformity`,
`cycles_per_stage` e `time_to_approval`. `reviewer_coverage` é a média das
reviews de stages com commit canônico; `human_writing_conformity` é a média da
coverage de todos os reviews de humanização com commit; `cycles_per_stage`
registra o maior ciclo com commit; e `time_to_approval` mede o tempo entre a
criação do manifesto e a aprovação de `humanize_gauntlet`, não a aprovação do QA
humano. Antes desse stage, o valor é `null`. Essas métricas são diagnósticas e
não alteram os gates.

## Execução sequencial

Processe um topic por vez. Para cada item, chame os stages normativos nesta ordem:

```text
research-topic → brief_review_gauntlet → write-post → critique-post
→ correction_gauntlet → humanize_gauntlet
```

Cada stage usa executor e revisor separados. Os Gauntlets gerais executam no máximo 5 ciclos; `humanize_gauntlet` permite até três reviews totais, contando o primeiro após a aplicação inicial de `li-human-pt` e no máximo duas correções orientadas pelos `required_fix`. Reviews legadas sem `review_scope` permanecem `strict`: coverage >=0.99, todos os 14 critérios >=9, hard failures e feedback vazios para passar. `brief_review_gauntlet` usa `factual`: coverage >=0.99, hard failures vazios e notas >=9 nos critérios factuais (credibilidade, uso de evidências, risco de alucinação e rastreabilidade das fontes); os demais são diagnósticos, e feedback nos critérios evidenciais precisa ser `required_fix`. `critique-post` usa `editorial`: required fixes, coverage e hard failures bloqueiam, enquanto `optional_suggestion` não gera retry. Humanização usa `review_scope: humanization`: os 14 critérios precisam ser exatamente 10/10, coverage >=0.99, `hard_failures` vazio e nenhum `required_fix` pendente. Não transforme preferência de estilo em required fix: a revisão precisa apontar um padrão de LLM identificável no texto. Preserve contexto da fonte, identidade/tarefa dos atores, compreensão local dos parágrafos, evidência, narrativa, criatividade e voz; não corte nem generalize esses elementos para encurtar. Coverage <0.99 em review scoped exige `coverage_gaps` e `required_fix` relacionado a um gap; feedback apenas opcional ou fix não relacionado bloqueia sem nova chamada ao executor. Reviews scoped classificam todo feedback com `kind`; `correction_gauntlet` recebe required fixes e hard failures, usando factual se claims/fontes mudaram e editorial caso contrário. As cinco notas e o veredicto de `li-human-pt` são estimativas diagnósticas e não substituem os 14 critérios nem os gates do Gauntlet. Resposta inválida, artefato ausente ou falha estrutural bloqueia o topic.

### Recuperação e fronteiras

O runner valida fila, checkpoints e journal antes de qualquer avanço. Um intent
pendente só pode ser recuperado com o payload idêntico e evidências completas;
qualquer divergência é fail-closed e preserva os arquivos. Não há nova tentativa
após o limite do stage (três reviews na humanização, cinco nos demais). Falha editorial bloqueia apenas o topic, e `next` prossegue
com a fila. O lote termina em `drafted`; aprovação humana e publicação são
etapas distintas, nunca executadas automaticamente aqui.

## Sequência Canônica

O lote registra e executa a sequência abaixo exatamente nesta ordem:

<!-- stage-sequence-example -->
```yaml
stages:
  - research-topic
  - brief_review_gauntlet
  - write-post
  - critique-post
  - correction_gauntlet
  - humanize_gauntlet
```

`publicar-linkedin` não faz parte da sequência e nunca é chamada por esta skill.

O primeiro ciclo de `humanize_gauntlet` aplica `li-human-pt` uma única vez; retries fazem somente correções pontuais para feedback obrigatório, sem reaplicar a skill. O batch termina com o topic `drafted` após a aprovação do Gauntlet (gate 10/10); o QA humano continua obrigatório. Scheduling remains outside this batch and belongs to the separate LinkedIn publishing plan. Publication or scheduling requires an explicit later call to `publicar-linkedin`, preceded by human approval in the QA (`qa-draft`).

## Requisitos editoriais da rodada

Fonte única: `docs/guia-escrita.md`. Resumo operacional:

- **Leitor-alvo:** o leitor não conhece as fontes; todo caso citado se sustenta sozinho.
- **Completude narrativa (4 batimentos):** promessa → quebra → reação → custo. Incompleto vira referência solta.
- **Duas etapas dentro de `write-post`:** elaborar primeiro o raciocínio/contexto completo e só então preparar a versão publicável buscando 2.750–3.000 caracteres de texto, sem o bloco interno de fontes. 2.750 é alvo, não mínimo obrigatório nem gate; não alongar artificialmente texto completo. O teto absoluto é 3.000 caracteres. Se uma ideia central não couber, apresentar duas opções ao autor, sem corte silencioso. A versão longa não é entregue por padrão.
- Essa elaboração ocorre dentro do stage existente `write-post`, sem criar stage ou persistência nova, e não altera seleção `ready_for_research`, fila congelada nem checkpoints. `critique-post` e revisões humanas avaliam a versão pronta para publicação. A entrada alternativa `develop-author-material` não seleciona topics e mantém sua política de persistência própria.
- **Fio narrativo:** a regra do autor abre; o caso entra como prova; aprendizado é consequência, não carimbo.
- Detalhes completos em `docs/guia-escrita.md`. O critério "uso de evidências" cobre a completude narrativa.

## Checklist Rápido

| Momento | Verificação |
|---|---|
| Seleção | somente `ready_for_research`; score e desempate determinísticos |
| Início | fila congelada em `runs/<run_id>/manifest.yaml` |
| Cada etapa | artefato e estado persistidos antes de avançar |
| Falha | `blocked` persistido; continuar para o próximo topic |
| Fim | draft em revisão (`drafted`) registrado; nenhuma publicação automática |

## Atualização final do painel operacional

Após a fila terminar ou ser interrompida, inclusive se um topic tiver sido marcado `blocked`, executar uma vez `python scripts/generate_conteudo_os.py` para refletir todos os checkpoints e artefatos efetivamente persistidos. Essa é a atualização final do lote; `write-post` não a repete durante chamadas internas. Não chamar o QA nem o Bloco 3.

## Erros Comuns

- Processar topics em paralelo ou alterar a fila depois do congelamento.
- Pesquisar um topic que não está `ready_for_research`.
- Pular qualquer review ou deixar de aplicar a única passagem de `li-human-pt` antes do `humanize_gauntlet`.
- Marcar `approved` dentro do lote — aprovação é decisão humana no QA (`qa-draft`).
- Recomeçar do início em vez de retomar do checkpoint válido.
- Chamar `publicar-linkedin` dentro da rodada.
