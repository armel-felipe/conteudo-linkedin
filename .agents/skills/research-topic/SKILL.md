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
- Material fornecido pelo autor é uma entrada de pesquisa separada, tratada por `develop-author-material`; não o converta em topic `ready_for_research` nem o insira no backlog.

## Entrada

- `topic_id` (ex.: topic_20260831_01)
- O topic correspondente em `research/topics/`
- Os signals do topic em `research/signals/`
- Skill `last30days` + ferramenta de busca web genuína do host, se disponível (`webfetch` isolado só abre URLs e não é busca)

Para a execução editorial normal, carregar também
`.agents/skills/last30days/references/editorial-compact-mode.md` e usar esse
modo como contexto operacional. A `SKILL.md` completa continua sendo a
autoridade para casos especiais e para as leis que não forem resumidas no modo
compacto.

## Saída

`research/briefs/<topic_id>.md` (formato da spec §17):

```markdown
# Research Brief

## Cobertura da pesquisa

Locale (`primary_language`, `target_region`, `additional_languages`): [preencher idioma principal, região-alvo e idiomas adicionais]
Janela (`window_start`, `window_end`, `as_of`): [preencher datas verificadas]

Queries planejadas (`planned_queries`):
| query | tool | providers | language | region | purpose | category |
|---|---|---|---|---|---|---|
| [preencher consulta planejada; remover linha se não usada] | [preencher last30days ou host_search] | [preencher IDs reais; usar [] se host_search não expõe provider] | [preencher idioma] | [preencher região] | [preencher supporting ou disconfirming] | [preencher categoria ou not applicable] |

Queries executadas (`executed_queries`):
| query | tool | providers | language | region | purpose | category |
|---|---|---|---|---|---|---|
| [preencher consulta realmente executada; remover linha se não usada] | [preencher last30days ou host_search] | [preencher IDs reais; usar [] se host_search não expõe provider] | [preencher idioma] | [preencher região] | [preencher supporting ou disconfirming] | [preencher categoria ou not applicable] |

Rotas/status (`route_status`):
| tool | provider | status | category |
|---|---|---|---|
| [preencher last30days ou host_search; remover linha se não usada] | [preencher provider real ou unknown] | [preencher available, used, no_results, partial, unavailable ou failed] | [preencher categoria ou not applicable] |

Gaps de cobertura (`coverage_gaps`): [preencher lista de lacunas verificadas; usar `[]` quando vazia]

Categorias manuais usadas (`manual_categories_used`): [preencher categorias host_search realmente pesquisadas; usar `[]` quando vazia]

Categorias indisponíveis (`unavailable_categories`): [preencher categorias sem rota disponível; usar `[]` quando vazia]

`research_coverage.runs[]` é salvo junto dos signals em `research/signals/signals_YYYY-MM-DD.yaml`. Este brief registra os dados de cobertura da execução. `tool` identifica a ferramenta (`last30days` ou `host_search`); `providers` contém IDs reais de providers/fontes, nunca o nome da ferramenta `last30days` nem de outra ferramenta. Para busca manual, cada linha planejada/executada usa `tool: host_search`, `providers: []` se o backend não for identificável (ou o ID real se exposto) e sua categoria na coluna `category`. Em `route_status`, registre `tool: host_search`, `provider: unknown` se não houver ID verificável, o `status` da rota e a `category` separadamente. Nunca usar `host_search` como provider. Status de rota não é status de claim.

## Tema
[preencher tema do topic]

## Pergunta
[preencher pergunta central]

## Tese potencial
[preencher tese provisória]

## O que está acontecendo
[preencher contexto factual verificado]

## Evidências
Source registry das origens efetivamente consultadas; atribua IDs estáveis (`source_01`, `source_02` etc.) e use-os no Claim ledger. Remova linhas não utilizadas; não salve placeholders.
`source_class` usa um destes valores: `primary`, `independent_reporting`, `research`, `company_statement`, `marketing_sponsored`, `opinion`, `community`, `other` ou `unknown`.
| source_id | title | url | date | source_class | independence_group | language/region | sponsored/ownership | summary/limitations |
|---|---|---|---|---|---|---|---|---|
| source_01 | [preencher título] | [preencher URL] | [preencher data] | [preencher classe controlada] | [preencher grupo ou unknown] | [preencher idioma/região ou unknown] | [preencher vínculo ou unknown] | [preencher resumo e limites] |

## Argumentos favoráveis
[preencher argumentos sustentados pelas evidências]

## Argumentos contrários
[preencher contrapontos sustentados pelas evidências]

## Pontos ainda incertos
[preencher incertezas verificadas]

## Conexão com experiência profissional
[preencher conexão com experiência real do autor]

## Research questions da frente
[preencher respostas às perguntas de pesquisa da frente; registrar quando não respondida]

## Claim ledger
| claim_id | claim | status | source IDs | source class | independence group | language/region | sponsored/ownership | limitations/contradictions |
|---|---|---|---|---|---|---|---|---|
| [preencher ID da claim] | [preencher afirmação material; remover linha se não usada] | [preencher confirmada, contradita, não localizada ou incerta] | [preencher source_ids do registry ou []] | [preencher classe da fonte ou unknown] | [preencher grupo de independência ou unknown] | [preencher idioma/região ou unknown] | [preencher patrocínio/ownership ou unknown] | [preencher limitações/contradições ou none] |

No status da claim, `não localizada` significa ausência de resultado na busca, não prova de falsidade; `incerta` inclui conflito/ambiguidade. Os estados de rota (`available`, `used`, `no_results`, `partial`, `unavailable`, `failed`) pertencem somente à coluna `route_status`, são distintos dos status da claim e nunca se convertem automaticamente em status da claim.

## Limitações da pesquisa
[preencher limitações, lacunas, conflitos entre fontes e grau de confiança]

## Possíveis ângulos
[preencher ângulo 1 baseado em evidência]
[preencher ângulo 2 baseado em evidência]
[preencher ângulo 3 baseado em evidência]
Substituir as linhas por ângulos baseados em evidência e remover slots não utilizados.

## Riscos de afirmações não verificadas
[preencher afirmações de risco e como qualificá-las]

Antes de salvar o brief, substituir ou remover todo marcador `[preencher ...]`; nenhum marcador template pode permanecer no arquivo persistido.
```

## Fluxo

1. Ler o topic e seus signals; identificar a locale-alvo (idioma e região) indicada pelo topic, signals e contexto do autor, registrando o que não estiver especificado como desconhecido.
2. Formular uma pergunta neutra e, antes das queries, escolher a arquitetura narrativa mais adequada entre as opções de `docs/guia-escrita.md`; manter essa escolha provisória até a evidência. Se a seleção depender de fatos, registrar a arquitetura como hipótese e pesquisar sem queries que pressuponham a tese. `grounding` identifica provider, não publisher/classe nem independência.
3. Montar o plano de pesquisa antes de buscar: queries na locale-alvo, rotas autorizadas por `config/sources.yaml`, fontes primárias pretendidas e busca desconfirmadora por evidência contrária para testar limites/refutar a interpretação inicial. Consultar providers via `last30days --diagnose` e aplicar a policy; executar `last30days` apenas com `requested_sources`. Se vazios e houver categoria manual disponível, usar somente busca genuína do host; `webfetch` isolado não conta. Sem rota, registrar lacuna e não deixar defaults serem escolhidos.
4. Executar busca de evidência favorável e desconfirmadora na locale planejada; abrir URLs dos signals e extrair fatos/números, e buscar fontes complementares apenas pela rota disponível. Registrar separadamente queries planejadas e executadas, sem atribuir cobertura à intenção.
5. Aplicar as `research_questions` da frente em `config/frentes.yaml`; para `food_delivery`, identificar a alavanca e o mecanismo, pesquisar separadamente evidência do acontecimento e dos resultados brasileiros e benchmarks globais, que não podem preencher lacunas de evidência do caso brasileiro; comparar citando contexto, resultados e limitações e explicitar o que é e não é comparável ao Brasil. Conectar com `memory/professional_experience.md` sem converter experiência em evidência externa.
6. Preencher evidências rastreáveis e o claim ledger para cada afirmação material, usando os campos do template: claim_id, claim, status, source IDs, source class, independence group, idioma/região, sponsored/ownership quando conhecido e limitations/contradictions.
7. Preencher `Cobertura da pesquisa` com locale, janela, queries planejadas e executadas, rotas/status, categorias manuais usadas/indisponíveis e gaps. Listar também argumentos favoráveis e contrários, pontos incertos, riscos e limitações.
8. Responder todas as research questions definidas para a frente, registrando também quando uma pergunta não puder ser respondida.
9. Salvar em `research/briefs/<topic_id>.md`, submeter o brief ao Gauntlet e só atualizar o status do topic para `researched` após aprovação no arquivo `research/topics/topics_*.yaml` correspondente.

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

O revisor deve retornar o contrato JSON de `docs/schemas/gauntlet-review.json`, mantendo os 14 critérios numéricos para compatibilidade. `brief_review_gauntlet` usa `review_scope: factual`: `coverage >= 0.99`, `hard_failures` vazio e notas >=9 nos quatro critérios factuais (`credibilidade`, `uso de evidências`, `risco de alucinação`, `rastreabilidade das fontes`) são gates; notas estilísticas são diagnósticas. Todo feedback scoped declara `kind: required_fix` ou `optional_suggestion`; falhas factuais não podem ser rebaixadas a opcionais. Se `coverage < 0.99`, declare `coverage_gaps` e associe um `required_fix` acionável a um critério listado; sem essa correspondência o gate bloqueia sem retry. Reviews sem scope continuam `strict` legado, com todos os critérios >=9 e feedback vazio para aprovação. Falhas factuais exigem correção e novo ciclo.

## Regras

- NUNCA inventar dados: toda evidência tem fonte/URL/data.
- Separar fato de opinião e de tendência.
- Registrar explicitamente o que NÃO foi verificado (riscos).
- Usar duas fontes independentes quando disponíveis; não contar republicações da mesma apuração como fontes independentes.
- A exigência de duas fontes independentes é topic-level quando disponíveis; não criar quota de duas fontes por claim. Republicações da mesma apuração não são independentes.
- Classificar source class, idioma, região, vínculo patrocinado e ownership somente quando verificável; desconhecidos ficam `unknown`. Registrar limites e contradições sem alegar cobertura não obtida.
- As linhas `[preencher ...]` são apenas marcadores do template e jamais ficam num brief persistido. Substituir pelos dados verificados; quando não houver dado, usar `unknown`, `not applicable` ou lista vazia conforme o campo. Nunca inventar números, URLs ou status.
- Incluir ao menos uma fonte primária quando disponível. Se não houver, registrar no brief uma justificativa explícita para a ausência e a limitação resultante.
- Responder todas as research questions da frente e registrar a conexão explícita com a experiência profissional do autor.
- Incluir uma seção de limitações com lacunas de cobertura, conflitos entre fontes e grau de confiança.
- O brief precisa da aprovação do Gauntlet antes de ser considerado `researched`; falha ou artefato incompleto mantém o topic bloqueado.
- O brief é a ÚNICA fonte de referência do write-post.

## Atualização do painel operacional

Depois que o brief aprovado e o status `researched` forem persistidos, executar `python scripts/generate_conteudo_os.py`. Não gerar o painel quando a pesquisa falhar sem persistir uma alteração exibida.

## Registro factual de caso (obrigatório)

O brief deve oferecer uma timeline/registro factual neutro para cada caso relevante, para que write-post possa contextualizá-lo sem pressupor que o leitor conhece as fontes. Registrar apenas o que estiver verificável nas fontes:

- expectativa ou promessa documentada, quando houver;
- evento, decisão e sequência temporal verificáveis;
- atores e respostas somente quando as fontes os identificarem;
- consequências disponíveis nas fontes;
- lacunas, pontos não verificados e limites de cobertura.

Os quatro batimentos (`promessa → quebra → reação → custo`) são capturados somente quando todos os pertinentes estão presentes nas fontes e quando a arquitetura selecionada exigir seu uso. Nunca inventar um beat; não bloquear um post analítico porque algum beat não existe. Horários, valores e citações literais só entram quando publicados/verificáveis; caso contrário, explicitar a lacuna.
