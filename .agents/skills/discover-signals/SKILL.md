---
name: discover-signals
description: Use quando for preciso encontrar sinais relevantes para o pipeline de conteúdo LinkedIn (descoberta diária de 20-50 sinais).
---

# Descoberta de Sinais

## Overview

Encontrar acontecimentos, discussões e ideias relacionadas às frentes do projeto, respondendo: "Sobre o que profissionais inteligentes estão discutindo, discordando ou mudando de opinião?" — NÃO "o que está trending?".

## Quando Usar / Quando NÃO Usar

- Usar: descoberta diária de sinais; antes de cluster-signals.
- NÃO usar: criar posts; definir opinião final; inventar dados; resumir apenas notícias populares.

## Entrada

- `config/frentes.yaml` (frentes, prioridades, keywords, research_questions, exploratory_questions)
- `config/sources.yaml` (categorias, pesos e mapeamentos explícitos)
- Skill `last30days` (ferramenta primária de pesquisa)
- Busca web manual somente quando uma ferramenta de busca genuína do host estiver disponível; `webfetch` isolado não prova disponibilidade de busca

## Fluxo

1. Ler `config/frentes.yaml` e `config/sources.yaml`; definir locale da busca por frente/topic (idioma e região-alvo) com base nas frentes e no pedido explícito, sem presumir que resultados globais cobrem evidência local.
2. Antes de pesquisar, executar `${LAST30DAYS_PYTHON:-python3} .agents/skills/last30days/scripts/last30days.py --diagnose` sem consulta, obter `available_sources` do JSON e chamar `research_source_policy.py --available-sources <ids-separados-por-vírgula>`. Adicionar `--manual-web-available` somente se o host realmente expõe uma ferramenta de busca web (uma ferramenta que recebe consulta e retorna resultados); `webfetch` isolado, que abre URLs conhecidas, não satisfaz isso. Usar `requested_sources` e `source_weights` no `last30days --plan`. Se `requested_sources` estiver vazio e houver `manual_search_categories`, não chamar `last30days`: pesquisar somente pelo host nas categorias listadas. Se ambas as rotas estiverem vazias, não pesquisar nem permitir seleção implícita de defaults; registrar lacuna e shortfall.
3. Preparar um plano por frente incluindo locale/idioma/região, queries de recência e evidência, fontes e pesos autorizados, e uma busca de contrapontos para cada candidato (termos para refutar ou limitar a interpretação inicial).
4. Em modo diversidade, dividir aproximadamente metade das queries entre as keywords atuais e metade entre as `exploratory_questions` da frente. As perguntas devem buscar mudança, conflito, consequência, comportamento, redistribuição de poder ou prática contraintuitiva, sempre com recência e evidência.
5. Para cada frente (por prioridade), executar `last30days --plan` somente se `requested_sources` não estiver vazio, com queries, locale, providers e pesos definidos; complementar apenas com busca host genuína para `manual_search_categories`.
 6. Para cada frente que definir `research_questions` em `config/frentes.yaml`, aplicar essas perguntas ao avaliar os candidatos a signal. Para `food_delivery`, exigir evidência para o acontecimento brasileiro; registrar benchmarks globais como comparação separada, sem tratá-los como evidência de que o mesmo evento ou resultado ocorreu no Brasil. Distinguir em cada signal fato reportado, interpretação da fonte e hipótese de análise.
7. Para cada candidato, buscar também contrapontos e registrar se a busca foi executada, resultados localizados ou não localizados e fontes usadas; ausência de contraponto localizado não prova inexistência.
8. Registrar nota de cobertura com queries efetivamente executadas, locale, status de fontes/rotas (`available`, `used`, `no_results`, `partial`, `unavailable` ou `failed`), categoria manual usada ou indisponível, providers disponíveis, lacunas por idioma/região e shortfall. Distinguir plano de execução real; não marcar busca como executada se não ocorreu.
9. Classificar, quando houver evidência suficiente, `diversity.context`, `diversity.mechanism`, `diversity.actor` e `diversity.change_type`. Se não houver segurança, usar `unknown`; não inventar classificação.
10. Converter cada descoberta relevante em um Signal no formato abaixo (metadados desconhecidos recebem `unknown`) e salvar em `research/signals/signals_YYYY-MM-DD.yaml` (data de hoje).

### Reposição da meta do Bloco 1

Quando a descoberta estiver sendo executada para completar a leva do Bloco 1, a meta é entregar cinco topics que passem pelos gates de novidade e diversidade. Se o scoring reportar menos de cinco aprovados, voltar aqui e buscar sinais novos, com queries/recortes distintos; não reciclar o mesmo sinal nem tentar reabilitar um topic reprovado. A nova leva de sinais passa novamente por `cluster-signals` e `score-opportunities`. Parar abaixo de cinco somente quando novas buscas não trouxerem evidência suficiente; registrar buscas tentadas, resultado e causa do shortfall.
## Formato do Signal (YAML)

O arquivo diário tem `research_coverage` como irmão de `signals`; cada execução acrescenta um item em `runs`. `research_coverage.runs[]` é persistido ao lado de `signals` em `research/signals/signals_YYYY-MM-DD.yaml`. Persistir somente o que ocorreu: `planned_queries` descreve intenção, enquanto `executed_queries` lista exclusivamente consultas realmente despachadas. Não reescrever arquivos históricos para adicionar cobertura.

```yaml
research_coverage:
  runs:
    - run_id: "run_YYYYMMDD_NNN"
      as_of: YYYY-MM-DD
      window_start: YYYY-MM-DD
      window_end: YYYY-MM-DD
      locale:
        primary_language: pt-BR
        target_region: BR
        additional_languages: [en]
      planned_queries:
        - query: "consulta planejada"
          tool: last30days
          providers: [grounding]
          language: pt-BR
          region: BR
          purpose: supporting # supporting | disconfirming
        - query: "busca manual planejada"
          tool: host_search
          providers: []
          category: news
          language: pt-BR
          region: BR
          purpose: disconfirming
      executed_queries:
        - query: "consulta realmente executada"
          tool: last30days
          providers: [grounding]
          language: pt-BR
          region: BR
          purpose: supporting # supporting | disconfirming
        - query: "busca manual realmente executada"
          tool: host_search
          providers: []
          category: news
          language: pt-BR
          region: BR
          purpose: disconfirming
      route_status:
        - tool: last30days
          provider: grounding
          status: used # available | used | no_results | partial | unavailable | failed
        - tool: host_search
          provider: unknown
          category: news
          status: partial
      manual_categories_used: []
      unavailable_categories: []
      coverage_gaps: []
signals:
  - id: signal_YYYYMMDD_NNN
    title: "Título curto e específico"
    # Demais campos seguem o formato Signal abaixo.
```

Cada item de `planned_queries` e `executed_queries` inclui `query`, `tool` (`last30days` ou `host_search`), `providers` (IDs reais da recuperação, por exemplo `reddit`, `grounding`, `arxiv`; para busca manual use `[]` quando o provider não for identificável ou o ID real se exposto), `language`, `region` e `purpose` (`supporting` ou `disconfirming`). Consulta manual inclui também `category`. `tool` identifica a ferramenta/rota de execução; `providers` identifica as fontes/provedores solicitados ou usados, nunca o nome da ferramenta. `route_status` usa campos separados `tool`, `provider` e `status` (`available`, `used`, `no_results`, `partial`, `unavailable` ou `failed`); para `host_search`, inclui `category` e usa `provider: unknown` quando não houver ID verificável. A cobertura registra queries realmente executadas, categorias manuais usadas ou indisponíveis e lacunas por idioma/região. Se uma busca planejada não ocorreu, ela não aparece em `executed_queries`; registre a causa em `coverage_gaps`.

Campos do signal:

```yaml
id: signal_YYYYMMDD_NNN
title: "Título curto e específico"
pillars:
  - ia_aplicada
source:
  type: article | reddit | hn | youtube | report | linkedin | web
  publisher: Nome
  url: https://...
  published_at: YYYY-MM-DD
observation: "O que foi observado, em uma frase."
analysis_lens:
  reported_fact: "Fato reportado pela fonte, sem acrescentar inferências."
  source_interpretation: "Interpretação ou enquadramento atribuído explicitamente à fonte."
  analysis_hypothesis: "Hipótese analítica a testar; não apresentar como fato."
debate:
  side_a: "Posição A"
  side_b: "Posição B"
evidence:
  - "Evidência 1 (com fonte)"
  - "Evidência 2 (com fonte)"
possible_angle: "Ângulo possível para o autor"
author_connection: "Conexão com a experiência do autor (memory/professional_experience.md)"
scores:
  freshness: 0-10
  relevance: 0-10
  debate: 0-10
  evidence: 0-10
  author_fit: 0-10
  originality: 0-10
  linkedin_fit: 0-10
created_at: YYYY-MM-DD
status: discovered
diversity:
  context: [varejo]
  mechanism: [confianca]
  actor: [gestor]
  change_type: [falha]
source_metadata:
  source_class: unknown
  language: unknown
  region: unknown
  sponsored: unknown
  independence_group: unknown
```

## Cobertura de fontes

Cobertura de fontes: `research_coverage.runs[]` é salvo junto dos signals em `research/signals/signals_YYYY-MM-DD.yaml`. `query.routes` usa ferramentas e IDs/providers como exemplos já definidos; `route_status.provider` identifica o provider real, nunca o tool `last30days`. Provider é fonte/ID de recuperação, distinto do `tool`; `source_class` descreve o publisher após recuperação. `grounding` é somente um provider disponível, não uma classe de evidência nem uma lane independente para cada categoria. Nunca usar `last30days` como provider nem afirmar cobertura não obtida; registrar `fonte indisponível` quando aplicável.

## Regras

- 20-50 signals por execução.
- NÃO inventar dados: todo signal tem fonte com URL.
- NÃO escrever posts nem definir opinião final.
- Sinais devem incluir: acontecimentos recentes, discussões com opiniões divergentes, mudanças de comportamento, novas tecnologias, pesquisas recentes, decisões controversas, cases, falhas, aprendizados, novas práticas.
- Para IA Aplicada: distinguir aplicações em produção, pilotos, promessas sem comprovação, resultados mensuráveis e problemas de implantação.
- Em cada novo Signal, preencher `analysis_lens` e manter fato, interpretação da fonte e hipótese analítica em campos separados; hipótese não substitui evidência.
- Usar `pillars` com o nome da frente (chave do YAML de frentes).
- O modo diversidade varia o mecanismo e o recorte dentro da mesma frente; não cria sinais genéricos ou evergreen.

## Erros comuns

- Confundir trending com debate real.
- Inventar evidências sem fonte.
- Escrever opinião final do autor no signal.
- Ignorar as research_questions da frente ia_aplicada.

## Atualização do painel operacional

Depois de salvar ou alterar os signals em `research/signals/signals_*.yaml`, executar `python scripts/generate_conteudo_os.py`. Rodar somente após a persistência; uma pesquisa sem alteração persistida não regenera o painel.
