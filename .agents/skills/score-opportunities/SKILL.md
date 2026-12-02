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
2. `research/topics/topics_YYYY-MM-DD.html` — **visualização navegável dos temas (obrigatória)**

### HTML de temas (obrigatório)

Ao fim da pontuação, gerar `research/topics/topics_YYYY-MM-DD.html` com o gerador:

```bash
python scripts/generate_topics_html.py research/topics/topics_YYYY-MM-DD.yaml
```

O gerador lê o YAML de topics e os signals correspondentes e produz um card por topic com: score em destaque, `topic_id` copiável, status, pilar(es), tese, pergunta central, veredito de novidade (com delta e evento novo), barras dos 7 critérios, nº de sinais, conexão com o autor, a **origem** — os sinais que compõem o tema, com título, fonte e URL — e os links para os artefatos. Separa visualmente os temas `ready_for_research` dos `candidate`. O arquivo é versionado junto com os topics. Sem ele, a etapa não está concluída.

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
8. Gerar `research/topics/topics_YYYY-MM-DD.html` com score, os dois resultados de gate, explicações de similaridade, motivos de rejeição, candidatos aprovados, progresso da meta (ex.: 3/5) e links de artefatos.
9. Rodar `python scripts/sync_backlog.py --check` para confirmar que o backlog está alinhado ao status real dos topics (fail-closed).

## Regras

- Pontuar com base nas evidências reais do topic (não no potencial imaginado).
- author_fit alto exige conexão real com memory/professional_experience.md.
- Não inflar notas para "empurrar" um tema favorito.
- O HTML de temas é obrigatório e versionado: sem ele, a etapa não está concluída.
- Topic sem `novelty` válido não entra no backlog, mesmo com score alto. O gate é fail-closed.
- Topic abaixo do limite de diversidade não entra no backlog nem na fila do Bloco 2, mesmo com score total alto; não relaxar o limite para fechar cinco.
- A meta de cinco é completada com novos sinais e novos candidatos, não com temas penalizados, duplicados ou repetidos dentro da própria leva.
