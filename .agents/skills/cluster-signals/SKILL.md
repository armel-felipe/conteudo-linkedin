---
name: cluster-signals
description: Use quando houver signals coletados que precisem ser agrupados em temas (etapa 2x/semana do pipeline de conteúdo LinkedIn).
---

# Clusterização de Sinais

## Overview

Agrupar Signals que tratam do mesmo fenômeno em Topics, cada um com pergunta central e tese possível.

## Quando Usar / Quando NÃO Usar

- Usar: 2x/semana, quando houver signals acumulados.
- NÃO usar: com poucos signals (menos de ~10) — aguardar acúmulo.

## Entrada

- `research/signals/signals_*.yaml` (todos os signals não clusterizados)
- `research/topics/topics_*.yaml` (topics `published`/`archived` — histórico para o gate de novidade)

## Saída

`research/topics/topics_YYYY-MM-DD.yaml`:

```yaml
topics:
  - id: topic_YYYYMMDD_01
    title: "Título do tema"
    pillars:
      - ia_aplicada
    signals:
      - signal_YYYYMMDD_001
      - signal_YYYYMMDD_002
    central_question: "Pergunta central do tema"
    possible_thesis: "Tese possível"
    author_connection: strong | medium | weak
    novelty:
      verdict: new | revisited | duplicate
      vs_published: [topic_YYYYMMDD_NN]   # obrigatório se revisited
      delta: "O que este tema afirma que o publicado não afirmava"  # obrigatório se revisited
      new_case: "Evento/fonte posterior ao post publicado, se houver"
    status: candidate
```

## Gates de elegibilidade (ambos obrigatórios)

Antes de criar um topic, comparar com o histórico (`published`/`archived`) e declarar `novelty`:

1. **`verdict: new`** — o fenômeno não foi tratado em nenhum post publicado. `vs_published` deve ficar vazio.
2. **`verdict: revisited`** — o fenômeno já foi tratado, mas há delta verificável. Exige `vs_published` (o topic anterior) e `delta` (a diferença afirmada). O delta precisa ser substantivo: não pode ser a tese anterior reescrita.
3. **`verdict: duplicate`** — é o mesmo tema sem delta. O topic nasce `duplicate` e **não entra no backlog**.

O único critério que dá garantia real de novidade é **evento novo**: um acontecimento posterior ao post publicado. Nesse caso, registrar em `new_case`. Sem evento novo, a novidade depende do delta declarado — que é verificável, mas não garantido.

O gate de novidade é **fail-closed**: topic sem `novelty` válido não é elegível para o Bloco 2, mesmo com `status: ready_for_research`.

### Gate forte de diversidade

Além da novidade, comparar cada candidato com os topics publicados/arquivados e com os candidatos da leva. Usar as dimensões estruturadas `diversity` — mecanismo, contexto, ator e tipo de mudança — junto da tese, pergunta central e evidências/sinais. Coincidência de termos ou pilar isolado não prova repetição; diferença de título ou de fonte, por outro lado, não prova novidade substantiva.

Aplicar o mínimo definido em `config/scoring.yaml`. Distância abaixo do mínimo reprova o candidato para esta leva: registrar `diversity_gate` com a distância, limite, dimensão coincidente e IDs mais próximos; não marcar `ready_for_research`, não incluir no backlog e não reconsiderar o mesmo candidato como elegível para completar a meta. A classificação desconhecida ou ausência de histórico necessário não conta como distância suficiente: falhar fechado e reportar a limitação.

Ao selecionar vários candidatos para a mesma leva, comparar cada um também com os já aprovados nessa leva; candidatos quase duplicados não podem contar como dois dos cinco.

## Fluxo

1. Ler todos os signals.
2. Agrupar por fenômeno comum (mesmo assunto, mesmo debate, mesma mudança).
3. Para cada grupo, formular: título, pergunta central, tese possível.
4. Avaliar a conexão com o autor (strong/medium/weak) usando memory/.
5. **Aplicar o gate de novidade** e o gate de diversidade (ver acima), antes de pontuar ou promover.
6. Atualizar o status dos signals agrupados para `clustered` no arquivo de signals (`research/signals/signals_*.yaml`).
7. Salvar os topics em `research/topics/topics_YYYY-MM-DD.yaml`, com status e motivos de gate persistidos; só candidatos aprovados nos dois gates podem seguir para `ready_for_research`.

## Regras

- Um signal pode aparecer em no máximo 1 topic.
- Sinais que não formam grupo com ninguém ficam de fora (não forçar).
- Signals agrupados passam a `status: clustered`; topics nascem com `status: candidate`.
- A tese possível deve ser opinativa, não neutra.
- Todo topic carrega `novelty`; sem ele o topic não é elegível.
- Revisitar tema só é permitido com evento novo (`new_case`) ou delta declarado e verificado.
- Um sinal/tema rejeitado por similaridade não volta à fila desta leva; a reposição exige novos sinais e um novo candidato, sujeito aos mesmos gates.
- Não afrouxar o limite de diversidade para atingir a meta de cinco.
- Não pontuar aqui — scoring é do score-opportunities.

## Atualização do painel operacional

Depois de persistir os status atualizados dos signals e o YAML de topics, executar `python scripts/generate_conteudo_os.py`. A regeneração só atualiza a visualização e não inicia scoring ou outro bloco.
