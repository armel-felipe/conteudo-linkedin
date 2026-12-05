---
name: score-opportunities
description: Use quando houver topics candidatos que precisem ser pontuados e ranqueados no backlog (etapa 2x/semana do pipeline de conteúdo LinkedIn).
---

# Pontuação de Oportunidades

## Overview

Pontuar cada Topic candidato (0-10 por critério) e gerar o backlog ranqueado de oportunidades de conteúdo.

## Quando Usar / Quando NÃO Usar

- Usar: 2x/semana, após cluster-signals.
- NÃO usar: para pontuar signals individuais (só topics).

## Entrada

- `research/topics/topics_*.yaml`
- `config/scoring.yaml` (pesos)

## Critérios (0-10 cada)

freshness, relevance, debate, evidence, author_fit, originality, linkedin_fit, distance_from_recent_topics

## Fórmula

score = (freshness*0.15 + relevance*0.15 + debate*0.15 + evidence*0.10 + author_fit*0.15 + originality*0.10 + linkedin_fit*0.05 + distance_from_recent_topics*0.15) * 10 → 0-100

Cada critério é avaliado de 0 a 10; a soma ponderada (máximo 10) é multiplicada por 10 para o score final em escala 0-100.

## Saída

Duas saídas obrigatórias:

1. `content/backlog.md` (formato da spec §15)
2. `research/topics/conteudo_os.html` — **painel operacional único e atualizado (obrigatório)**

### Painel operacional (obrigatório)

Depois de persistir topics e backlog, regenerar o painel consolidado:

```bash
python scripts/generate_conteudo_os.py
```

O painel agrega as levas ativas até `drafted`, com score, tese, pergunta central, sinais de origem, gates e links locais para os artefatos existentes. YAMLs por leva permanecem como fonte de verdade e os HTMLs datados existentes são preservados. `scripts/generate_topics_html.py` segue disponível somente para reproduzir páginas históricas; não é uma saída operacional obrigatória.

### Backlog

`content/backlog.md` (formato da spec §15):

```markdown
# Content Backlog

## 92 — Título do tema

Pilares: IA Aplicada / Logística

Tese: ...

Por que agora: ...

Evidências disponíveis: N

Experiência pessoal relacionada: Alta | Média | Baixa

Status: ready_for_research
```

## Fluxo

1. Ler topics e scoring.yaml.
2. Aplicar o gate de novidade: duplicados ou sem `novelty` válido são inelegíveis.
3. Calcular distância/diversidade em relação ao histórico e aos demais candidatos da leva. O limite de `config/scoring.yaml` é um **gate eliminatório**, não apenas um fator de ranking: abaixo do mínimo, excluir da elegibilidade para o Bloco 2, registrar a razão e não incluir no backlog.
4. Pontuar os candidatos que passaram pelos gates nos 8 critérios (0-10), incluindo a distância como fator de ordenação entre elegíveis.
5. Ordenar por score decrescente e eliminar sobreposição entre candidatos aprovados: temas que não possam ambos passar o limite quando comparados entre si não contam como dois slots.
6. Meta do Bloco 1: obter cinco topics distintos aprovados pelos dois gates. Se houver menos, voltar a `discover-signals`, buscar sinais novos, clusterizar novos candidatos e repetir os gates sem alterar o limiar. Um topic reprovado não é revertido nem substituído por outro reprovado. Se novas buscas não renderem cinco aprovados, registrar o shortfall e sua causa.
7. Manter no backlog somente oportunidades elegíveis, ranqueadas (5–10 quando houver esse volume); marcar `ready_for_research` apenas topics que passaram pelos dois gates.
8. Após persistir os topics e o backlog, rodar `python scripts/generate_conteudo_os.py` para atualizar `research/topics/conteudo_os.html`.
9. Rodar `python scripts/sync_backlog.py --check` para confirmar que o backlog está alinhado ao status real dos topics (fail-closed).

## Regras

- Pontuar com base nas evidências reais do topic (não no potencial imaginado).
- author_fit alto exige conexão real com memory/professional_experience.md.
- Não inflar notas para "empurrar" um tema favorito.
- O painel operacional único é obrigatório e derivado dos artefatos; regenerá-lo após persistir dados.
- Topic sem `novelty` válido não entra no backlog, mesmo com score alto. O gate é fail-closed.
- Topic abaixo do limite de diversidade não entra no backlog nem na fila do Bloco 2, mesmo com score total alto; não relaxar o limite para fechar cinco.
- A meta de cinco é completada com novos sinais e novos candidatos, não com temas penalizados, duplicados ou repetidos dentro da própria leva.

## Atualização do painel operacional

Após persistir status/score dos topics e gravar o backlog, executar `python scripts/generate_conteudo_os.py`. Essa chamada encerra a atualização visual desta etapa e não inicia pesquisa ou redação.
