# Design: Qualidade editorial baseada em pesquisa, estrutura e voz

**Status:** aprovado conceitualmente pelo autor; aguardando revisão desta especificação antes do plano de execução.

## Objetivo

Melhorar a qualidade final dos posts para que pesquisa e revisão desenvolvam o raciocínio, o contexto e a voz do autor, em vez de comprimir cedo demais o texto ou encaixá-lo em um formato único. Tornar cobertura e limitações da pesquisa visíveis e aprender com correções do autor somente quando ele autorizar o registro.

## Problema observado

O projeto tem regras fortes contra erro factual e publicação indevida, mas os contratos também impõem um molde narrativo amplo, um limite de tamanho antes da etapa de condensação e revisões genéricas com gates rígidos. O resultado pode ser formalmente correto e ainda perder nuance, estrutura e voz. A política de pesos em `config/sources.yaml` é documentada, mas não foi localizada como entrada ativa do fluxo atual de descoberta/pesquisa. Os registros de scoring existentes são inconclusivos para medir a relação entre seleção, qualidade do post e correções do autor.

O projeto deve distinguir fatos observados de hipóteses sobre viés ou qualidade. O piloto definido abaixo medirá os resultados antes de alterar pesos ou concluir que uma fonte ou etapa produz viés sistemático.

## Decisões de design

### 1. Biblioteca de estruturas narrativas

Os quatro batimentos (`promessa → quebra → reação → custo`) permanecem como um formato disponível para narrativas de caso, não como obrigação para todo post. Se uma etapa não estiver sustentada por evidência, ela é marcada como desconhecida ou não aplicável, nunca completada por inferência.

Após pesquisa e antes de redigir, selecionar a estrutura que melhor corresponda às evidências e ao objetivo do autor. A biblioteca inicial inclui:

1. Caso: expectativa → ruptura → resposta → consequência.
2. Decisão sob pressão: situação → informação disponível/lacunas → opções/trade-offs → decisão → consequência.
3. Mecanismo operacional: funcionamento → ponto de mudança/falha → atores afetados → consequência.
4. Conflito de interesses: atores/posições → quem controla/paga/ganha → evidência/contraponto → implicação.
5. Número com contexto: o que a métrica mede → o que exclui → comparação/recorte → conclusão limitada.
6. Antes/depois: estado anterior → intervenção → mecanismo → resultado observado/limites.
7. Tese analítica: afirmação → evidências → objeção/limites → conclusão.

Essas formas são opções, não templates de preenchimento. Se nenhuma for adequada, o autor e o agente podem escolher outra, explicando brevemente por que ela acompanha a evidência.

### 2. Variação formal sem rotação mecânica

Manter um registro leve de padrões recentes de abertura, arquitetura, organização do corpo e fecho, a partir de posts publicados no workspace. A revisão pode alertar para repetição, mas não troca uma estrutura apropriada apenas para produzir variedade. A abertura acompanha a arquitetura escolhida: posts de tese/análise podem abrir com a regra do autor; posts guiados por caso/decisão podem abrir com um fato ou decisão verificados e derivar depois a leitura de liderança. Nesse caso, a tensão analítica deve aparecer já na abertura para que o post não se reduza a notícia. A regra do autor continua sendo uma opção, não uma exigência universal. Evitar aberturas, listas, perguntas finais e frases de efeito automáticas. A pergunta final é opcional; a rubrica avaliará a adequação do fecho, não a presença obrigatória de uma pergunta.

### 3. Pesquisa com cobertura declarada e busca de contrapontos

Cada pesquisa começa por uma pergunta neutra e um plano de busca com janela de tempo, região e idiomas relevantes. A tese permanece provisória até a etapa de evidências. O plano inclui busca deliberada por evidência que possa contrariar a hipótese inicial.

O registro de evidências classifica afirmações materiais, com fontes e status, e registra:

- idioma e região consultados;
- tipo da fonte: primária, reportagem independente, opinião, marketing/patrocinada ou discussão comunitária;
- independência entre fontes e republicações;
- vínculo da fonte com a afirmação, qualidade verificável e limitações;
- evidência favorável, contrária e ausente;
- fontes indisponíveis/falhas de recuperação e como afetam a conclusão.

Aplicar `config/sources.yaml` ao planejamento de descoberta/pesquisa ou, caso o formato não seja compatível com o planejador ativo, alterar a configuração/documentação para que não prometa pesos sem efeito. A escolha final de fontes continua sendo contextual. Não exigir um número universal de fontes independentes por afirmação: quando a confirmação independente não existir, declarar a limitação.

Para um caso local, fontes estrangeiras podem fornecer comparação, mas não substituem evidência local necessária à conclusão. Conteúdo patrocinado e declarações de empresas podem provar que a declaração foi feita; não provam por si só adoção, eficácia ou resultado.

### 4. Redação em duas etapas

**Etapa de desenvolvimento:** construir o raciocínio completo com contexto e evidências, sem aplicar o limite de 3.000 caracteres. Preservar títulos, ordem e tese do autor por padrão. Essa é uma etapa de trabalho, não uma entrega longa adicional automática. Entregar a versão completa somente se o autor pedir ou se uma decisão de condensação exigir que ele escolha entre alternativas. A persistência continua dependendo de pedido explícito.

Para executar revisões/Gauntlet sem pedido de salvamento, materializar o artefato apenas numa área temporária aprovada pelo host, com `persistence_dir=None`; remover o arquivo ao terminar. Se uma ferramenta de pesquisa salvar relatórios automaticamente, redirecionar sua saída para a mesma área temporária e removê-la ao final; não usar a biblioteca pessoal de pesquisa como destino implícito. Não escrever rascunho, relatório bruto, review com trechos ou estado de execução em `content/drafts/`, `runs/` ou na biblioteca pessoal sem opt-in. Se a área temporária não estiver disponível, fazer a revisão em conversa e declarar que o checkpoint formal não foi persistido, sem criar um artefato permanente como atalho.

**Etapa de publicação:** preparar uma versão LinkedIn com até 3.000 caracteres, contando o texto e as fontes inseridas no post. A faixa atual de 900–1.500 caracteres e 150–250 palavras permanece preferencial, não um gate; textos entre 1.501 e 3.000 são válidos quando o raciocínio ou as fontes exigem contexto. A exceção atual de aproximadamente 1.600 caracteres deixa de funcionar como teto intermediário. O registro completo de evidências permanece separado; a publicação inclui as fontes essenciais usadas para sustentar as afirmações centrais. Informar quais nuances ou evidências foram deixadas de fora. Se o limite exigir cortar uma ideia central, apresentar as opções de corte ao autor, sem remover silenciosamente. O limite vale para a versão de publicação, não para a etapa de desenvolvimento.

### 5. Revisão editorial em duas camadas

As duas revisões recebem o texto original imutável, objetivo/público, estrutura escolhida, registro de evidências, versão atual e alterações feitas. Nenhuma revisão deve pedir ao autor uma fonte que o fluxo deveria pesquisar; se a fonte não for localizada, registrar a lacuna.

**Revisão factual (gate duro):** verifica afirmações materiais, cronologia, números, autoria das declarações, independência das fontes, inferências causais e contrapontos. Erro material, evidência central insuficiente ou atribuição incorreta bloqueiam a passagem, com feedback específico. Não pode inventar confirmação nem substituir uma lacuna por uma inferência apresentada como fato. O gate rígido usa critérios relevantes a fatos e evidências; notas de abertura, pergunta/fecho e estilo não podem bloquear uma revisão factual.

**Revisão editorial (feedback orientador):** avalia se a arquitetura escolhida serve à evidência, se o raciocínio flui, se contexto e explicações enriquecem o argumento, se a voz e a estrutura do autor sobreviveram e se o texto foi condensado sem perda indevida. Deve classificar feedback como `required_fix` ou `optional_suggestion`. Toda nota editorial abaixo de 9 precisa vir acompanhada de feedback visível associado ao critério; uma alternativa estilística recebe `optional_suggestion`. Só erros objetivos, quebra de instrução explícita, contradição interna ou problema que impeça a compreensão podem ser `required_fix`; alternativas de frase, ritmo, abertura, lista ou estilo são opcionais. Sugestões opcionais não afetam aprovação, coverage ou ciclos e nunca são aplicadas automaticamente. Não muda tese, título ou ordem sem pedido/autorização. O fecho pode ser uma conclusão, uma implicação ou uma pergunta genuína.

Coverage abaixo de 0.99 é uma falha de completude da revisão, não um problema de estilo. Em reviews scoped, declarar `coverage_gaps` (critérios não cobertos) e só aceitar retry se houver `required_fix` para ao menos um desses gaps; `optional_suggestion` ou um `required_fix` não relacionado não satisfazem essa condição. Sem correspondência, bloquear fail-closed em vez de repetir uma execução sem instrução corretiva. Reviews `strict` legadas preservam seu contrato anterior.

A aprovação humana permanece necessária para QA. O agente não aprova, publica nem agenda automaticamente. Hashtags só são inseridas no estado editorial previsto pelo fluxo existente.

### 6. Aprendizado com correções, mediante opt-in

Rascunhos e diffs não são salvos por padrão. Durante a conversa, o agente pode identificar categorias de correção (por exemplo: falta de contexto, corte excessivo, estrutura alterada sem autorização, fonte fraca, transição brusca, voz genérica). Só quando o autor autorizar registrar aprendizado, salvar as categorias e uma regra geral, sem o texto integral nem trechos do rascunho. O registro deve ser útil para ajustar estilo ou processo e excluir dados pessoais/sensíveis.

As correções não serão convertidas automaticamente em regras globais: uma preferência específica de um post não vira padrão universal sem confirmação do autor. Quando houver opt-in, persistir apenas categorias e orientação geral em `research/audits/editorial-feedback.yaml`; não incluir texto integral, citações do draft ou diffs.

## Fluxo proposto

1. Identificar modo e objetivo do post.
2. Congelar o original, headings, tese e instruções que não devem mudar.
3. Planejar pesquisa neutra e contrapontos.
4. Pesquisar; montar cobertura e registro de evidências.
5. Fazer o gate factual das evidências antes de usá-las; corrigir atribuições e marcar lacunas.
6. Escolher a arquitetura narrativa compatível com o material e desenvolver o raciocínio completo.
7. Preparar a versão publicável de até 3.000 caracteres; registrar o que foi cortado/adiado e pedir escolha se a compressão ameaçar uma ideia central.
8. Revisar a versão publicável em duas camadas: factual (gate duro, somente critérios de evidência) e editorial (correções necessárias separadas de sugestões opcionais).
9. Executar as passagens obrigatórias de escrita humana na versão publicável; elas não podem disparar ciclos de reescrita apenas por preferência estilística.
10. Revalidar fontes, significado, fecho e limite de caracteres depois da humanização.
11. Entregar em conversa como `drafted`, com registro de evidências e nota sucinta de cortes/limites; persistir somente a pedido.
12. Depois de correção do autor, pedir opt-in antes de registrar regra de aprendizado. QA humano, aprovação e publicação seguem as fronteiras existentes.

## Avaliação piloto

Antes de mudar scoring ativo ou declarar que o viés foi resolvido, testar o design em quatro tarefas congeladas e variadas: narrativa de caso, análise de decisão, tema orientado por dados e rascunho integral de autor. Para cada tipo, comparar um replay do fluxo atual com o proposto usando a mesma entrada e o mesmo conjunto de evidências, evitando que uma nova busca altere a comparação. Selecionar com o autor os exemplos e usar posts publicados como referência positiva; se não houver pares de draft e versão aprovada verificáveis, registrar essa ausência e não alegar melhoria quantitativa. Não usar engajamento de LinkedIn como proxy único de qualidade.

Medir por caso:

- proporção de afirmações materiais com fonte rastreável e status explícito;
- cumprimento das instruções de preservar headings/tese;
- cobertura de idioma/região e contrapontos relevantes;
- se a estrutura escolhida corresponde ao material;
- número e tipo de correções substantivas necessárias do autor;
- se a versão de publicação respeita 3.000 caracteres sem corte silencioso;
- ciclos até conclusão e tempo de revisão, interpretados como diagnósticos, não como qualidade por si sós.

O piloto registra apenas métricas estruturadas sem conteúdo textual e as persiste em `research/audits/editorial-feedback.yaml` somente se o autor der opt-in. Sem consentimento, nenhum dado específico de caso é gravado; o resultado do piloto permanece restrito à sessão e não sustenta uma conclusão quantitativa persistente. O piloto não altera pesos de scoring automaticamente. Qualquer mudança de score precisa de amostra congelada, decisão editorial reconciliada, qualidade observada e aprovação humana.

## Critérios de sucesso

- O formato é escolhido depois de observar as evidências e os quatro batimentos deixam de ser universais.
- O plano de busca documenta território, idioma, tipos de fonte e contrapontos; lacunas críticas aparecem no texto/registro.
- A fonte configurada tem efeito verificável na busca ou a documentação deixa de alegar pesos ativos.
- A etapa de desenvolvimento pode acrescentar contexto sem ser comprimida pelo limite de publicação.
- A condensação para LinkedIn respeita 3.000 caracteres e registra perdas importantes para decisão do autor.
- A revisão factual e a editorial têm escopos separados e recebem o original/contexto corretos.
- Correções do autor nunca são persistidas sem opt-in; nenhum texto integral ou trecho é guardado no registro de aprendizado.
- O piloto mostra menor perda estrutural e reduz correções substantivas recorrentes, ou identifica claramente quais hipóteses não se confirmaram.
- Nenhuma aprovação, publicação ou agenda automática é introduzida.

## Fora de escopo

- Publicar, agendar ou aprovar automaticamente.
- Salvar rascunhos ou diffs sem pedido explícito.
- Alterar pesos ativos de scoring sem auditoria e autorização.
- Forçar todos os posts à mesma estrutura, quantidade de tópicos, abertura ou pergunta final.
- Tratar métricas de engajamento como medida suficiente da qualidade editorial.

## Interfaces a detalhar no plano de execução

- Mapear quais mudanças são contratuais/documentais e quais exigem alterar o código/planner de pesquisa.
- Definir o schema sem texto do opt-in em `research/audits/editorial-feedback.yaml` e a validação que impede gravação sem consentimento explícito.
- Escolher com o autor os quatro exemplos do piloto. Se uma referência não tiver par original/aprovado verificável, manter o caso como qualitativo, não como comparação quantitativa.
