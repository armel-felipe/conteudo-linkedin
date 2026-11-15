# Research Brief

## Cobertura da pesquisa

Locale (`primary_language`, `target_region`, `additional_languages`): en; global; [pt-BR] (rodada de descoberta complementar, não usada como evidência central deste brief)
Janela (`window_start`, `window_end`, `as_of`): 2026-10-10 a 2026-11-09; verificado em 2026-11-09

Queries planejadas (`planned_queries`):
| query | tool | providers | language | region | purpose | category |
|---|---|---|---|---|---|---|
| Perplexity Teammates persistent project context and multi-client agent memory | last30days | [arxiv, grounding, hackernews, linkedin, reddit] | en | global | supporting | product launch and primary documentation |
| How do persistent AI agents manage project context, memory freshness, and separation across clients? | last30days | [arxiv, grounding, hackernews, linkedin, reddit] | en | global | exploratory | user practices and operational mechanisms |
| Independent tests, failures, costs, and limitations of Perplexity Teammates or persistent agents | last30days | [arxiv, grounding, hackernews, linkedin, reddit] | en | global | disconfirming | independent evidence, counterpoints, costs |

Queries executadas (`executed_queries`):
| query | tool | providers | language | region | purpose | category |
|---|---|---|---|---|---|---|
| Perplexity Teammates persistent project context and multi-client agent memory | last30days | [arxiv, grounding, hackernews, linkedin, reddit] | en | global | supporting | product launch and primary documentation |
| How do persistent AI agents manage project context, memory freshness, and separation across clients? | last30days | [arxiv, grounding, hackernews, linkedin, reddit] | en | global | exploratory | user practices and operational mechanisms |
| Independent tests, failures, costs, and limitations of Perplexity Teammates or persistent agents | last30days | [arxiv, grounding, hackernews, linkedin, reddit] | en | global | disconfirming | independent evidence, counterpoints, costs |

Rotas/status (`route_status`):
| tool | provider | status | category |
|---|---|---|---|
| last30days | grounding | used | web retrieval |
| last30days | hackernews | used | community discussion |
| last30days | linkedin | used | professional discussion |
| last30days | reddit | used | community discussion |
| last30days | arxiv | no_results | research papers |
| last30days | x | unavailable | social discussion |
| host_search | unknown | no_results | not applicable |

Cobertura observada no resultado bruto Last30Days: Web 11, Hacker News 6, LinkedIn 11, Reddit 16, arXiv 0; X indisponível. O próprio resultado alertou que a evidência de topo estava concentrada em uma fonte. As buscas nativas do host não retornaram resultados; `webfetch` foi usado para abrir e verificar URLs, não como mecanismo de busca. A rota LinkedIn apresentou conteúdo, mas os posts são sobretudo ecos do anúncio e não evidência independente de desempenho.

Gaps de cobertura (`coverage_gaps`): ["Nenhum teste independente de desempenho ou segurança do Teammates localizado na janela.", "A evidência de uso real e resultados de produção é insuficiente; exemplos de uso no lançamento são da própria empresa.", "A busca de arXiv não encontrou resultados e X estava indisponível.", "Busca nativa do host sem resultados; não houve categoria manual utilizada.", "Resultados de comunidade são relatos autoselecionados, não amostra representativa nem auditoria do produto.", "O limite de fontes do resultado Last30Days estava concentrado, com repetição de material promocional e cobertura secundária dependente das páginas oficiais."]

Categorias manuais usadas (`manual_categories_used`): []

Categorias indisponíveis (`unavailable_categories`): ["social discussion"]

## Tema

Agentes persistentes que acompanham projetos precisam conservar contexto útil sem desatualizá-lo nem misturá-lo entre projetos ou clientes.

## Pergunta

Quando agentes passam a acompanhar projetos entre sessões, que contexto deve persistir e como evitar retrabalho, informação desatualizada ou mistura entre clientes?

## Tese potencial

Memória persistente pode reduzir a reexplicação e a coordenação, mas esse ganho ainda não está demonstrado para o Teammates em uso real. Para ser operacionalmente útil, o contexto precisa ter escopo definido, atualização verificável e revisão humana; memória acumulada por si só não prova continuidade confiável nem isolamento eficaz.

## O que está acontecendo

Em 4 de novembro de 2026, a Perplexity publicou o lançamento de Teammates: agentes de trabalho que, segundo a empresa, assumem responsabilidades recorrentes, coordenam tarefas e outros agentes, monitoram ferramentas conectadas e mantêm objetivos, histórico de tarefas e arquivos compartilhados entre execuções. A empresa descreve solicitações de aprovação, apresentação de resultados para revisão, possibilidade de o usuário assumir ou redirecionar o desktop e ambientes separados para cada agente. O acesso inicial é uma prévia de pesquisa na web para assinantes individuais Max; iOS foi anunciado como próximo, e Enterprise não está incluído por padrão. Esses são recursos e exemplos descritos pelo fornecedor, não resultados independentes.

O help center acrescenta que agentes no mesmo Project compartilham contexto, arquivos e instruções; permissões seguem as dos plugins e projetos conectados, enquanto computadores, navegadores e cookies são separados por agente. A documentação afirma ainda que projetos complexos, paralelismo, arquivos grandes e automações frequentes podem consumir mais créditos. A página de preços consultada lista Max por US$ 167/mês quando faturado anualmente e 10.000 créditos Computer mensais. O preço é do plano Max, não uma taxa incremental comprovada do Teammates, e não informa custo típico por tarefa.

**Registro factual e timeline neutra**
- **2026-11-04 — anúncio:** a publicação oficial apresenta agentes para trabalho complexo e contínuo, com coordenação, memória entre execuções, monitoramento e retorno para revisão. Os exemplos de marketing, vendas, suporte e operações são cenários propostos pela própria empresa.
- **2026-11-05 — disponibilidade e condições:** help center descreve a prévia de pesquisa individual Max na web, sem inclusão padrão para Enterprise. Os documentos oficiais explicam permissões herdadas, contexto compartilhado em Projects e ambientes individuais separados.
- **2026-11-06 — discussão pública:** a thread do Hacker News sobre gestão de contexto entre projetos/clientes expõe práticas variadas e tensões sobre atualização, escopo, custo e retrabalho. É discussão, não teste do produto.
- **2026-11-07 — pergunta de confiança:** um tópico de Reddit pergunta se usuários confiariam a um agente um projeto de vários dias; seis pontos e sete comentários no resultado consultado. Outro post em r/perplexity_ai pergunta se vale migrar para Max; quatro pontos e onze comentários. Ambos são sinais pequenos de interesse, não avaliação de eficácia.
- **Consequência verificada até a data de corte:** há anúncio, disponibilidade limitada e conversas iniciais. Não foram localizados dados independentes de implantação, ganhos de tempo/custo/qualidade, taxa de erro, incidentes de mistura de contexto ou avaliação longitudinal. Portanto, não há base para afirmar que o produto já reduziu coordenação ou que seu isolamento falha.

## Evidências

| source_id | title | url | date | source_class | independence_group | language/region | sponsored/ownership | summary/limitations |
|---|---|---|---|---|---|---|---|---|
| source_01 | Teammates are agents for complex, ongoing work | https://www.perplexity.ai/en-GB/hub/blog/teammates-are-agents-for-complex-ongoing-work | 2026-11-04 | company_statement | perplexity | en/global | Perplexity, fabricante do produto; não aplicável | Fonte primária para o anúncio e recursos alegados; cenários e benefícios são declarações promocionais, não validação independente. |
| source_02 | Get started with Perplexity teammates | https://www.perplexity.ai/help-center/en/articles/2026102601-perplexity-teammates | 2026-11-05 (página consultada; atualização indicada pela fonte) | primary | perplexity | en/global | Perplexity, fabricante do produto | Documenta acesso preview, memória, Projects, permissões, isolamento e créditos; documentação do fornecedor não prova eficácia prática. |
| source_03 | Perplexity pricing | https://www.perplexity.ai/hub/pricing | consultada em 2026-11-09 | primary | perplexity | en/global | Perplexity, fabricante do produto | Lista Max a US$167/mês no faturamento anual e 10.000 créditos Computer mensais; não discrimina custo por Teammate ou por tarefa. |
| source_04 | Perplexity Teammates: What They Are and How They Compare | https://cellcog.ai/blog/perplexity-teammates/ | 2026-11-05 | opinion | cellcog | en/global | CellCog; seu fundador declara que a empresa vende plataforma concorrente de agentes | Afirma não haver testes independentes publicados e que custos típicos/capacidade por conta não estavam estabelecidos; conflito declarado, avaliação interessada. Confirmação primária independente do estado preview/credits vem de source_02, mas não dos juízos competitivos. |
| source_05 | Ask HN: How do you manage your AI agents' context across clients and projects? | https://news.ycombinator.com/item?id=50403153 | 2026-11-06 (thread; consulta posterior mostrava 70 pontos e 50 comentários) | community | hacker_news_thread_50403153 | en/global | Comunidade; participantes incluem autores de ferramentas próprias, com divulgações em alguns comentários | Relatos descrevem notas/arquivos por projeto, registros de decisão, separação por diretório e custo de tokens; thread não representa população nem testa Teammates. O registro do signal consultado anteriormente anotava contagem diferente; contagens variam no tempo. |
| source_06 | What if your AI assistant could keep working on a project for days? | https://www.reddit.com/r/AIToolTalks/comments/1xq6kuy/what_if_your_ai_assistant_could_keep_working_on_a/ | 2026-11-07 | community | reddit_thread_1xq6kuy | en/global | Reddit; ownership individual desconhecido | Pergunta sobre confiança em agente de longa duração; amostra muito pequena (6 pontos, 7 comentários no resultado), sem teste reportado. |
| source_07 | Perplexity Teammates - worth it? | https://www.reddit.com/r/perplexity_ai/comments/1xp8g2j/perplexity_teammates_worth_it/ | 2026-11-06 | community | reddit_thread_1xp8g2j | en/global | Reddit; ownership individual desconhecido | Pergunta se vale atualizar para Max e se alguém testou; evidência de incerteza de compra, não de custo/eficácia. |

## Argumentos favoráveis

- A documentação oficial define um mecanismo plausível para reduzir rebriefing: manter objetivos, arquivos e histórico de tarefas entre execuções, além de compartilhar arquivos e instruções no escopo do Project (source_01, source_02). Isso demonstra a proposta e o desenho declarado, não ganho observado.
- As respostas na thread do HN oferecem exemplos práticos de registros curtos de decisão, diretórios por cliente/projeto e documentação com estados (aprovado/rejeitado), que podem diminuir repetição e tornar contexto mais legível (source_05). São relatos pessoais; não permitem estimar eficácia média.
- Ambientes, navegadores e cookies separados por agente e permissões herdadas de conectores/projetos são controles declarados relevantes para isolamento (source_02). Sua eficácia operacional não foi auditada de forma independente nesta pesquisa.

## Argumentos contrários

- A documentação descreve o serviço como prévia de pesquisa e avisa que tarefas complexas, paralelas ou frequentes podem consumir mais créditos; não há custo típico por tarefa ou medida publicada de retorno (source_02, source_03).
- Em HN, participantes mencionam problemas difíceis de resolver apenas armazenando mais histórico: quando registrar decisões importantes, como detectar informação obsoleta e quanto contexto carregar. Outros indicam custo de tokens ou preferência por contextos menores (source_05). São relatos e opiniões, não incidência medida.
- O post da CellCog, concorrente declarado, aponta como não estabelecidos o custo típico e o limite de agentes por conta e diz não haver testes independentes publicados (source_04). A ausência de testes também é consistente com as fontes primárias, que não fornecem resultados de produção, mas o enquadramento do concorrente deve ser atribuído.
- Perguntas de Reddit sobre confiança em tarefas longas e valor de uma assinatura Max mostram questões ainda abertas no debate inicial, mas não comprovam falhas ou rejeição (source_06, source_07).

## Pontos ainda incertos

- Se a memória seleciona e atualiza fatos decisórios corretamente ao longo do tempo, inclusive após mudanças e correções.
- Se usuários conseguem auditar o que foi lembrado, corrigir itens, expirar informação e rastrear sua origem; os documentos consultados não estabelecem esses resultados.
- Como se comporta a fronteira entre contexto pessoal, contexto de Project e clientes distintos em tarefas reais, além da separação técnica declarada entre ambientes.
- Quantos agentes podem ser usados por conta, qual o consumo típico por tarefa/execução e se ganhos operacionais compensam créditos e revisão humana.
- Quais ações são executadas autonomamente versus submetidas a aprovação em cada conector, e quem pode interromper uma tarefa em cada etapa. A empresa diz que há revisão e que o usuário pode assumir/redirecionar o desktop, mas não há avaliação externa do funcionamento desses controles.
- Não há resultados independentes publicados na janela que mostrem adoção em produção, qualidade, falhas ou retorno mensurado.

## Conexão com experiência profissional

O autor tem experiência documentada com automação, agentes, dados operacionais, padronização de informações e priorização, além de artefatos persistentes e gates no próprio pipeline. Isso oferece conexão contextual com a questão de manter decisões legíveis e escopadas entre trabalhos. Não há evidência de que o autor tenha adotado ou testado Perplexity Teammates, nem pesquisa própria com usuários desse produto; a experiência não deve ser apresentada como validação externa.

## Research questions da frente

1. **Quem está usando IA em produção, e para quê?** Não localizado para Teammates. A empresa descreve casos de uso possíveis em marketing, vendas, suporte, operações e pesquisa, mas são exemplos do fornecedor, não confirmações de uso em produção (source_01, source_02).
2. **Que ganhos estão sendo relatados: tempo, custo, qualidade ou receita?** Não há ganhos quantitativos independentes localizados. Redução de coordenação é promessa/hipótese; nenhuma medida observada foi encontrada.
3. **Quais aplicações falharam?** Não foram encontrados relatos verificáveis de falha específica do Teammates. Comentários discutem dificuldades gerais de memória e contexto em agentes, sem testar o produto (source_05); não generalizar como falhas confirmadas.
4. **Onde a decisão humana continua indispensável?** A documentação apresenta revisão de resultados e solicitações de aprovação e permite assumir/redirecionar o desktop (source_01, source_02). A decisão humana é necessária para verificar escopo, dados lembrados, permissões e ações de saída; a pesquisa não mediu se as interfaces fornecem contexto suficiente para isso.
5. **Quais competências os líderes precisam desenvolver?** Inferência analítica, não resultado de estudo: definir escopo e propriedade da memória, estabelecer revisão e atualização, limitar permissões e avaliar resultado/custo antes de ampliar autonomia. As fontes não medem competências de liderança.
6. **O debate está falando de automação ou de aumento da capacidade das equipes?** O posicionamento oficial enfatiza delegação de trabalho contínuo e coordenação para que pessoas se concentrem em resultados (source_01), combinando automação e assistência. Comunidade discute ferramentas e organização do trabalho, mas não há avaliação do efeito sobre capacidade das equipes (source_05).
7. **Quais casos são reais e quais são apenas marketing?** Fato real verificável: lançamento e condições de acesso descritos nas páginas oficiais. Os cenários comerciais são exemplos propostos pela Perplexity. A thread HN contém relatos de práticas dos participantes, porém não verifica o produto; não foi localizado caso independente de adoção do Teammates com resultados (source_01, source_02, source_05).
8. **O agente executa a ação (write real) ou só recomenda?** A empresa afirma que pode agir em ferramentas conectadas, monitorar mudanças e preparar ou executar tarefas, e que algumas saídas podem exigir aprovação. O alcance efetivo de cada ação e seus limites por conector não foram verificados por teste independente (source_01, source_02).
9. **Como o agente é avaliado depois do deploy?** Não localizado procedimento ou resultado independente de avaliação pós-deploy. O help center menciona revisar resultados e gerir créditos, mas não publica protocolo de qualidade/segurança ou métricas longitudinais (source_02).
10. **Quem tem autoridade para interromper o agente?** A documentação diz que o usuário pode assumir e direcionar o desktop e mudar a responsabilidade atribuída; a empresa menciona pedidos de aprovação. Detalhes sobre interrupção em todas as integrações e ações em andamento não foram estabelecidos nesta pesquisa (source_01, source_02).
11. **Quanto custa cada execução e onde o custo aparece?** Não há preço por execução localizado. A página lista Max por US$167/mês com cobrança anual e 10.000 créditos Computer por mês; o help center diz que paralelismo, arquivos grandes e automações frequentes consomem mais créditos (source_02, source_03). Isso não é uma taxa incremental do Teammates nem permite calcular custo típico.

## Claim ledger

| claim_id | claim | status | source IDs | source class | independence group | language/region | sponsored/ownership | limitations/contradictions |
|---|---|---|---|---|---|---|---|---|
| claim_01 | A Perplexity anunciou Teammates em 4 de novembro de 2026 como agentes para trabalho complexo e contínuo. | confirmada | [source_01] | company_statement | perplexity | en/global | Fabricante do produto | Confirma o anúncio, não as alegações de resultado. |
| claim_02 | A Perplexity afirma que os agentes mantêm objetivos, histórico de tarefas e arquivos compartilhados entre execuções, monitoram trabalho e podem pedir aprovação. | confirmada | [source_01, source_02] | company_statement; primary | perplexity | en/global | Fabricante do produto | Fontes do mesmo grupo empresarial; declarações de capacidade não são validação independente de desempenho. |
| claim_03 | A prévia inicial é para assinantes individuais Max na web e não inclui Enterprise por padrão. | confirmada | [source_01, source_02, source_04] | company_statement; primary; opinion | perplexity; cellcog | en/global | Perplexity é proprietária; CellCog é concorrente declarado | A documentação oficial é fonte primária; detalhes de acesso podem mudar durante o rollout. |
| claim_04 | A documentação declara computadores/navegadores/cookies separados por agente e permissões herdadas de plugins e Projects conectados. | confirmada | [source_02] | primary | perplexity | en/global | Fabricante do produto | Declaração de arquitetura; eficácia e isolamento real não foram auditados independentemente. Não há evidência de falha de isolamento. |
| claim_05 | A página de preços lista Max por US$167/mês no faturamento anual e 10.000 créditos Computer mensais. | confirmada | [source_03] | primary | perplexity | en/global | Fabricante do produto | Preço do plano, não custo incremental do Teammates nem custo típico de execução. |
| claim_06 | Projetos complexos, paralelos, com arquivos grandes ou automações frequentes podem usar mais créditos. | confirmada | [source_02] | primary | perplexity | en/global | Fabricante do produto | Aviso qualitativo; consumo por tarefa não quantificado. |
| claim_07 | A thread HN registra práticas variadas para manter e separar contexto entre projetos/clientes e preocupações com atualização e custo. | confirmada | [source_05] | community | hacker_news_thread_50403153 | en/global | Comentários individuais, alguns com divulgação de ferramentas próprias | Descreve conteúdo de discussão, não prevalência, desempenho validado ou teste de Teammates; contagens variam com o tempo. |
| claim_08 | Usuários independentes demonstraram que Teammates reduz retrabalho ou melhora qualidade em produção. | não localizada | [] | unknown | unknown | en/global | unknown | Não foi encontrado estudo/caso independente na busca; ausência de resultado não prova que não existam fora da cobertura consultada. |
| claim_09 | O produto apresenta falha comprovada de isolamento entre clientes. | não localizada | [] | unknown | unknown | en/global | unknown | Nenhuma falha comprovada localizada. A documentação declara isolamento; não foi testada. Não afirmar vulnerabilidade. |
| claim_10 | A CellCog afirma que não havia testes independentes publicados, custo diário típico nem limite de agentes por conta estabelecidos. | confirmada | [source_04] | opinion | cellcog | en/global | CellCog, concorrente declarado | Avaliação publicada por concorrente; não é auditoria independente. Primárias confirmam preview e créditos, mas não publicam essas métricas. |
| claim_11 | Reddit mostrou interesse/perguntas iniciais sobre confiança em trabalho longo e valor de Max, sem evidência representativa de eficácia. | confirmada | [source_06, source_07] | community | reddit_thread_1xq6kuy; reddit_thread_1xp8g2j | en/global | Autores individuais desconhecidos | Threads pequenas; não inferir opinião geral ou experiência de uso. |

## Limitações da pesquisa

Confiança **alta** para data do anúncio, funcionalidades descritas, condições de acesso e aviso de créditos enquanto declarações/documentação do fornecedor; **baixa** para eficácia, adoção, segurança efetiva e retorno operacional. A evidência primária é abundante para o que o produto diz oferecer, mas não para resultados. Não foram encontrados testes independentes, papers arXiv ou casos verificados de uso em produção nesta janela. O material Last30Days alertou concentração da evidência em uma fonte; múltiplos posts em LinkedIn e páginas web repetem o anúncio e não devem ser contados como corroboração independente. O artigo CellCog é útil para registrar perguntas não respondidas, mas tem conflito comercial explicitamente declarado. HN e Reddit são conversas autoselecionadas; contagens de engajamento mudam e não medem eficácia. Buscas nativas do host não trouxeram resultados. A documentação oficial menciona ambiente separado, então qualquer afirmação de isolamento inadequado, vazamento entre clientes ou falha de memória deve permanecer não verificada, e não ser inferida de riscos gerais.

## Possíveis ângulos

1. **Do histórico à memória de projeto:** o lançamento torna explícita a promessa de continuidade; o debate HN mostra que o problema prático não é guardar tudo, mas manter decisões relevantes legíveis, atuais e vinculadas ao projeto certo. Tratar como hipótese de desenho, não como resultado do produto.
2. **A unidade de valor é o trabalho poupado, não a memória armazenada:** a Perplexity promete acompanhamento e follow-through, mas não publicou ganho medido; testar a promessa exigiria comparar retrabalho, correções, tempo de revisão e créditos consumidos.
3. **Isolamento declarado versus governança comprovada:** distinguir as salvaguardas descritas pela Perplexity (ambiente por agente, permissões herdadas, revisão) da eficácia ainda não auditada; não insinuar vazamento ocorrido.

## Riscos de afirmações não verificadas

- Não dizer que Teammates já provou reduzir retrabalho, economizar tempo ou elevar receita/qualidade; não há medidas independentes.
- Não apresentar cenários de marketing, vendas, suporte ou operações como clientes/casos reais da Perplexity: são exemplos publicados pelo fornecedor.
- Não afirmar que agentes misturam contextos ou que o isolamento é falho. A documentação declara ambientes separados; segurança real permanece sem teste independente localizado.
- Não tratar posts de LinkedIn, Reddit ou HN como pesquisa representativa, validação de produto, ou consenso sobre confiança e adoção.
- Não converter a crítica do concorrente CellCog em fato neutro sem atribuição. O conflito é declarado.
- Não chamar US$167/mês de preço incremental do Teammates nem projetar custo por tarefa. É o preço publicado do plano Max no faturamento anual; a própria documentação só informa que o consumo varia.
- Não afirmar que Teammates tem limite de agentes inexistente ou que não há controles de interrupção; detalhes não localizados significam lacuna documental/pesquisa, não inexistência.
- Não atribuir citações literais ou resultados a comentários sem contexto; a thread HN documenta práticas relatadas, com autopromoção/disclosures e posições divergentes.
