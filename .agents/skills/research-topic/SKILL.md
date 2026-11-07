---
name: research-topic
description: Use quando um topic do backlog for escolhido para virar post e precisar de pesquisa aprofundada (gera o research brief).
---

# Pesquisa de Tema

## Overview

Pesquisa aprofundada de um topic escolhido, produzindo um brief confiável com fatos, números, estudos, opiniões, contrapontos e riscos — tudo rastreável.

## Quando Usar / Quando NÃO Usar

- Usar: apenas quando um topic for escolhido para virar post (status ready_for_research).
- NÃO usar: para descobrir sinais (isso é do discover-signals); para escrever o post (isso é do write-post).

## Entrada

- `topic_id` (ex.: topic_20260831_01)
- O topic correspondente em `research/topics/`
- Os signals do topic em `research/signals/`
- Skill `last30days` + busca web manual (webfetch)

Para a execução editorial normal, carregar também
`.agents/skills/last30days/references/editorial-compact-mode.md` e usar esse
modo como contexto operacional. A `SKILL.md` completa continua sendo a
autoridade para casos especiais e para as leis que não forem resumidas no modo
compacto.

## Saída

`research/briefs/<topic_id>.md` (formato da spec §17):

```markdown
# Research Brief

## Tema
## Pergunta
## Tese potencial
## O que está acontecendo
## Evidências
### Evidência 1
Fonte: | URL: | Data:
Resumo:
### Evidência 2
...
## Argumentos favoráveis
## Argumentos contrários
## Pontos ainda incertos
## Conexão com experiência profissional
## Research questions da frente
## Limitações da pesquisa
## Possíveis ângulos
1. 2. 3.
## Riscos de afirmações não verificadas
```

## Fluxo

1. Ler o topic e seus signals.
2. Re-rodar `last30days` no tema (aprofundado).
3. Abrir as URLs dos signals (webfetch) e extrair fatos/números.
4. Buscar imprensa/relatórios/estudos complementares (webfetch).
5. Aplicar as `research_questions` da frente do topic, quando configuradas. Para `food_delivery`, identificar a alavanca e o mecanismo; pesquisar evidência do acontecimento e dos resultados brasileiros separadamente das evidências dos benchmarks globais, que não podem preencher lacunas de evidência do caso brasileiro; comparar citando contexto, resultados e limitações; e explicitar o que é e não é comparável ao Brasil.
6. Preencher o brief com TODAS as evidências rastreáveis (fonte, URL, data).
7. Listar argumentos favoráveis e contrários, pontos incertos e riscos.
8. Conectar com memory/professional_experience.md.
9. Responder todas as research questions definidas para a frente, registrando também quando uma pergunta não puder ser respondida.
10. Salvar em `research/briefs/<topic_id>.md`, submeter o brief ao Gauntlet e só atualizar o status do topic para `researched` após aprovação no arquivo `research/topics/topics_*.yaml` correspondente.

## Cache de pesquisa

Antes de executar `last30days`, calcular uma chave determinística com
`topic_id`, janela (`window_start`/`window_end`), versão deste contrato e hash
da configuração de fontes. Se existir um brief completo com a mesma chave,
janela e configuração, reutilizá-lo e registrar `cache_hit` no run em vez de
repetir a pesquisa. Não reutilizar automaticamente resultados degradados:
`Sources: none`, erro de fontes, evidência fina ou ausência de fonte primária
devem gerar `cache_miss_degraded` e uma nova tentativa somente quando houver
mudança de janela, configuração ou instrução explícita. A chave e a decisão
devem ser persistidas junto ao checkpoint, sem colocar prompts ou respostas
brutas no log.

## Contrato de revisão do brief

O revisor deve retornar um objeto JSON conforme `docs/schemas/gauntlet-review.json`, sem campos extras. Os campos obrigatórios são `decision` (`approved` ou `feedback`), `coverage` (número entre 0 e 1), `criteria` (objeto não vazio com notas numéricas de 0 a 10), `hard_failures` (lista), `feedback` (lista de objetos com `criterion` e `message`) e `artifact` (caminho relativo não vazio do brief). Em aprovação, `coverage` deve ser `>= 0.99`, todos os critérios devem ser `>=9`, `hard_failures` deve ser uma lista vazia e `feedback` deve ser uma lista vazia. Em `feedback`, cada critério abaixo de 9 e a coverage abaixo de 0.99 precisam de feedback acionável. Qualquer `hard_failures` não vazio bloqueia.

## Regras

- NUNCA inventar dados: toda evidência tem fonte/URL/data.
- Separar fato de opinião e de tendência.
- Registrar explicitamente o que NÃO foi verificado (riscos).
- Usar duas fontes independentes quando disponíveis; não contar republicações da mesma apuração como fontes independentes.
- Incluir ao menos uma fonte primária quando disponível. Se não houver, registrar no brief uma justificativa explícita para a ausência e a limitação resultante.
- Responder todas as research questions da frente e registrar a conexão explícita com a experiência profissional do autor.
- Incluir uma seção de limitações com lacunas de cobertura, conflitos entre fontes e grau de confiança.
- O brief precisa da aprovação do Gauntlet antes de ser considerado `researched`; falha ou artefato incompleto mantém o topic bloqueado.
- O brief é a ÚNICA fonte de referência do write-post.

## Completude de caso (obrigatório)

O write-post vai usar os casos do brief para escrever para um leitor que NÃO conhece as fontes. Para isso, cada caso citado nas evidências precisa vir com os 4 batimentos capturados no Resumo, quando disponíveis na fonte:

1. **A promessa** — o que o sistema/produto deveria fazer (o que a automação ou a decisão "vendia").
2. **A quebra** — o que aconteceu de fato.
3. **A reação** — o que o cliente ou o operador fez.
4. **O custo** — o que isso custou, e para quem.

Além dos batimentos, capturar no Resumo os detalhes concretos que viram batidas de história: horários, valores, sequência de eventos, citações literais do cliente ou da fonte (entre aspas, com a tradução quando o original for em outro idioma). Um caso com só o número final não sustenta narrativa — se a fonte não trouxer os batimentos, registrar em "Pontos ainda incertos" o que falta.
