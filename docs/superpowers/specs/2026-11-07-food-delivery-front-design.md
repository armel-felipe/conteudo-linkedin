# Design: frente editorial de food delivery

## Objetivo

Criar uma frente editorial independente para acompanhar food delivery no Brasil e comparar decisões de negócio e operação com casos relevantes de outros mercados. A frente deve apoiar um comentário analítico: partir de uma notícia ou mudança verificável, identificar as alavancas envolvidas, comparar mecanismos e resultados com referências globais e explicitar o que pode — ou não — ser aprendido para o contexto brasileiro.

## Decisões aprovadas

- Criar uma frente própria, mantendo `logistica_last_mile_cx` inalterada.
- Cobrir iFood, 99Food, Keeta e Rappi, além de empresas e participantes do ecossistema relevantes para seus negócios no Brasil.
- Usar benchmarks globais relevantes mesmo quando a empresa comparada não opera no Brasil.
- Comparações devem avaliar semelhança de contexto, mecanismo e resultado; não presumir transferibilidade de uma prática entre mercados.

## Configuração proposta

Adicionar `food_delivery` a `config/frentes.yaml`, com nome **Food delivery e plataformas** e prioridade inicial 9, alinhada à frente de logística.

As keywords devem combinar:

- empresas e marcas do mercado brasileiro: iFood, 99Food, Keeta e Rappi;
- mecanismos de marketplace e operação: densidade local, aquisição e retenção, incentivos, comissões, promoções e cupons, publicidade, assinaturas, logística e fulfillment;
- referências globais de delivery e modelos adjacentes, incluindo empresas como DoorDash, Meituan, Grab e Deliveroo, sem limitar a pesquisa a empresas presentes no Brasil.

As `research_questions` devem conduzir a análise nesta ordem:

1. O que aconteceu e qual evidência confirma a mudança?
2. Qual empresa, mercado e participantes são afetados?
3. Qual alavanca de negócio ou operação está sendo acionada e por qual mecanismo?
4. Que benchmark global oferece comparação útil? Em que contexto, com quais resultados e limitações?
5. O que é comparável ou diferente no Brasil, e que comentário analítico os fatos sustentam?

As `exploratory_questions` devem procurar efeitos de segunda ordem, trade-offs e casos contraintuitivos — por exemplo, crescimento versus margem, subsídios versus retenção, conveniência versus custo operacional e escala versus qualidade de serviço.

## Fluxo e limites

- A descoberta continua usando o fluxo existente de `discover-signals`; a nova chave passa a ser mais uma frente configurada, sem alterar o contrato de signals ou topics.
- Cada signal deve distinguir fato reportado, interpretação da fonte e hipótese de análise. Benchmarks e resultados precisam de fontes verificáveis; a comparação não deve preencher lacunas de evidência do caso brasileiro.
- A pontuação, os gates de novidade e diversidade, a seleção do backlog e o fluxo editorial posterior permanecem inalterados.
- A frente ampla de logística continua cobrindo última milha, entrega e experiência do cliente que não sejam especificamente food delivery.
- A implementação deve verificar referências à lista de frentes em configuração, documentação e testes, atualizando apenas as necessárias para que a nova frente seja reconhecida sem hardcodes ou contagens desatualizadas.

## Critérios de aceitação

1. `config/frentes.yaml` contém uma nova frente `food_delivery`, com prioridade e perguntas aprovadas, sem renomear ou remover frentes existentes.
2. A configuração nomeia as quatro empresas brasileiras indicadas e inclui benchmarks globais como exemplos, sem torná-los uma lista fechada.
3. As perguntas orientam explicitamente o percurso notícia → alavanca/mecanismo → benchmark global → comparação contextualizada → comentário sustentado por evidência.
4. A configuração continua válida para o parser e para o fluxo de descoberta atual; verificações e testes relacionados às frentes passam.
5. Nenhuma mudança é feita aos gates, scoring, backlog ou etapas de escrita/publicação.

## Fora de escopo

- Criar fontes, integrações, dashboards ou métricas específicas para as empresas.
- Rebaixar, substituir ou reescrever a frente de logística.
- Automatizar a redação de opinião ou tratar benchmark como recomendação universal.
- Alterar a meta de sinais por frente, scoring, gates ou regras de publicação.
