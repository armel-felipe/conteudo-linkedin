---
name: develop-author-material
description: Use quando o autor fornecer um rascunho integral para pesquisar e revisar, ou uma consulta parcial que exija pesquisa e resposta com fontes sem alterar o draft.
---

# Desenvolver material do autor

## Objetivo e fronteira

Entrada alternativa do Bloco 2 para material fornecido pelo autor ou reação autoral a um signal. Não é uma seleção do backlog nem modifica o lote `run-editorial-batch`. Modo B, Modo C sem pedido de conversão e Modo A sem pedido de conversão não criam topic. Se o autor pedir explicitamente que o texto ou a reação a um signal vire um post do LinkedIn, cria-se um topic de origem `author_material` após pesquisa e gates de novidade/diversidade; ele entra em `drafted`, fora do backlog e sem busca de keywords/sinais do Bloco 1. Seguir as regras editoriais e de fontes de `docs/guia-escrita.md`.

Há três modos. Identifique o modo pela solicitação; se não estiver claro se o autor quer incorporar a resposta no texto, pergunte antes de editar.

## Modo A — Rascunho integral

Use quando o autor entrega um texto completo para checagem, complementação e revisão.

1. Preserve uma cópia do texto de entrada como referência de comparação.
2. Extraia as afirmações factuais, nomes, números, datas, relações causais e o contexto que sustenta a tese.
3. Antes das buscas, formule uma pergunta neutra, identifique locale (idioma e região) do material e prepare plano com rotas/fontes autorizadas por `config/sources.yaml`, busca favorável e busca desconfirmadora. Obtenha providers disponíveis por `last30days --diagnose`; aplique a policy e use apenas `requested_sources`. Se estiverem vazios, use categoria manual somente quando o host realmente oferecer busca web que retorna resultados; `webfetch` isolado não basta. Sem rota disponível, não invoque `last30days` com defaults e registre a lacuna.
4. Pesquise as afirmações e o contexto conforme o plano. Priorize fontes primárias e, quando disponíveis, confirme com fontes independentes. Registre buscas executadas, status das fontes, categorias manuais usadas ou indisponíveis, lacunas de cobertura/locale, título, URL e data; diferencie fato, interpretação e informação não confirmada. Não preencha lacunas por inferência como se fossem fatos.
5. Prepare um registro de evidências que associe cada afirmação material às fontes e indique status: confirmada, contradita, não localizada ou incerta. Traga contradições e lacunas à atenção do autor; não elimine silenciosamente uma afirmação central. Mantenha uma claim ledger com status, título/URL/data da fonte, source class, independence group, idioma/região, patrocínio/ownership quando conhecido, limitações e contradições. Metadados não verificados ficam `unknown`; não declare cobertura não obtida.
   Preserve a exigência de duas fontes independentes para o tema quando disponíveis, sem criar quota de duas fontes por claim. Republicações da mesma apuração não contam como independentes; registre a limitação quando não houver par independente.
6. Depois de inspecionar o registro de evidências, escolha a arquitetura que melhor acompanha o material e o objetivo do autor, usando os gatilhos da biblioteca na seção 6 de `docs/guia-escrita.md`. Se nenhuma das sete opções servir, escolha outra e justifique brevemente. Preserve a estrutura original do material — títulos e ordem — e a tese por padrão; alterações estruturais ou de tese exigem pedido explícito do autor. Preserve também a voz e o sentido autoral; assinale qualquer ponto que exija decisão. Os quatro batimentos só são usados quando todos pertinentes estiverem verificados e a arquitetura escolhida os exigir; nunca complete lacunas por inferência nem bloqueie análise por ausência de beat.
7. Desenvolva primeiro o argumento e contexto completos, sem aplicar o limite de publicação; em seguida prepare a versão final buscando 2.750–3.000 caracteres de texto, sem contar o bloco interno de fontes. 2.750 é alvo, não mínimo obrigatório nem gate; não alongue artificialmente um texto completo. O teto absoluto é 3.000 caracteres. Não corte silenciosamente: se uma ideia central não couber, apresente duas opções concretas ao autor. Não entregue a versão longa adicional por padrão. Não invente evidências nem atribua ao autor experiência não fornecida.
8. Rode revisão factual e editorial sobre a versão pronta para publicação. A factual bloqueia coverage <0.99, hard failures e problemas nos critérios credibilidade, uso de evidências, risco de alucinação e rastreabilidade; notas de estilo não bloqueiam. Se coverage <0.99, declare `coverage_gaps` e associe um `required_fix` acionável a um critério listado; sugestão opcional ou fix não relacionado bloqueia sem retry. A editorial bloqueia hard failures e `required_fix`, enquanto `optional_suggestion` permanece advisory. Todo review entrega os 14 critérios numéricos e classifica cada feedback scoped com `kind`.
9. Depois dessas revisões, aplique `li-human-pt` em uma única aplicação. Faça revisão crítica em `humanize_gauntlet`, com no máximo três ciclos totais e `review_scope: humanization`; aprove somente com coverage >=0.99, os 14 critérios exatamente em 10/10, nenhum hard failure e nenhum required fix pendente. Nos retries, corrija apenas feedback obrigatório e não reaplique a skill.
10. Preserve o contexto necessário para o leitor entender fontes/pesquisas, atores/agentes, tarefas, evidências e referentes de cada parágrafo. Não corte ou generalize esse material para retirar fórmulas de LLM; preserve tese, headings, estrutura, narrativa e voz. O revisor exige evidência textual de padrão de LLM e não inicia correção por preferência de estilo. As notas heurísticas da skill são diagnósticas; reporte o que ficou pendente.
11. Ao concluir as revisões, a etapa termina com um draft revisado em estado editorial `drafted`; convide o autor a fazer QA humano posterior, sem invocar nem concluir `qa-draft` automaticamente. Por padrão, entregue o draft na conversa, com registro de evidências e resumo das alterações, incertezas e itens que requerem decisão do autor. Ele fica fora do pipeline e não é persistido; salve em `content/drafts/` somente se o autor pedir explicitamente.
12. Se o autor pediu explicitamente que o rascunho vire um post do LinkedIn, use o fluxo de conversão abaixo depois de concluir Modo A. O pedido de salvar um draft sem intenção de publicação não basta. A conversão não é autorização para aprovar, publicar ou agendar.
13. Antes da resposta final, se uma correção explícita do autor revelar regra reutilizável, execute o gate de opt-in abaixo: mostre a proposta exata, pergunte se autoriza salvá-la e aguarde. O draft, a revisão ou uma ordem genérica para continuar não autorizam gravação.

### Conversão explícita para topic autoral

Só converta quando o autor declarar que o material deve virar um post. Não rode `discover-signals`, `cluster-signals`, busca de keywords, `score-opportunities` nem insira o topic em `content/backlog.md`. A pesquisa factual e o registro de evidências do Modo A continuam obrigatórios; novidade e diversidade também continuam fail-closed.

1. Prepare o draft final e o registro de evidências normalmente. Salve o draft atual em `content/drafts/` e o brief em `research/briefs/` somente como parte da conversão explicitamente solicitada; preserve o texto e o nome do arquivo.
2. Prepare metadados sem copiar o corpo do draft: `draft_file`, `evidence_brief_path`, `title`, `pillars`, `central_question`, `possible_thesis`, `author_connection`, `novelty` e as quatro dimensões de `diversity` (`context`, `mechanism`, `actor`, `change_type`). Não invente `signals` nem `scores`.
3. Mostre ao autor o topic proposto (pillar, pergunta central, tese, veredito de novidade, distância, tópicos próximos e evidências usadas). Só após o pedido explícito de conversão execute `python author_topic.py --confirm-conversion` com esse JSON de metadados por stdin. O comando cria um ID `topic_author_<data>_<slug>`, grava `origin: author_material`, associa o topic ao mesmo arquivo por `draft_file` e registra o brief. Não renomeie nem duplique o draft.
4. Se `novelty` ou `diversity` falhar, o topic fica `blocked`, não entra no backlog, no QA nem no agendamento; apresente o motivo e não afrouxe os gates. Se passar, o topic fica `drafted` e o draft segue para `qa-draft`.
5. A aprovação continua sendo uma decisão humana em `qa-draft`; só depois de o topic e o arquivo estarem marcados `approved` o Bloco 3 pode agendar. Nunca use `run-editorial-batch` para reescrever o draft já concluído pelo Modo A.

Os gates consultam o histórico canônico em `research/topics/`: novidade inclui topics publicados; diversidade inclui publicados, arquivados e estados ativos relevantes. A leitura inclui arquivos arquivados em subpastas. Registros atuais na raiz prevalecem sobre snapshots arquivados do mesmo ID; snapshots arquivados idênticos são deduplicados, e cópias divergentes só são resolvidas por uma escolha revisada no manifesto `research/topics/archive/topic-history-canonical.yaml`. Conflitos não resolvidos, arquivos de topic inválidos ou dimensões históricas necessárias ainda `unknown` bloqueiam a conversão com o motivo registrado. Não ignore o histórico nem reduza o limiar para contornar o bloqueio; o draft e o brief permanecem preservados.

Após a conversão explícita e salvamento do topic autoral, brief e draft, executar `python scripts/generate_conteudo_os.py`. Não executar para material apenas conversacional, consulta parcial, nem revisão sem salvamento.

### Artefatos temporários para revisão

Quando for necessário materializar um arquivo para o Gauntlet sem pedido de salvamento, use somente diretório temporário aprovado pelo host e chame `run_gauntlet(..., persistence_dir=None)`. Remova os artefatos temporários ao final. Se `last30days` salvar dados brutos, passe `--save-dir` apontando para esse diretório temporário e remova-os após a revisão. Não use `content/drafts/`, `runs/` ou a biblioteca pessoal como cache implícito. Se não houver diretório temporário aprovado, faça a revisão em conversa, sem criar persistência permanente.

## Modo C — Reação a um signal

Use quando o autor identificar explicitamente um signal existente e pedir uma reação autoral, por exemplo: “quero reagir ao signal_20261203_007”. A invocação autoriza pesquisar e preparar a resposta/draft na conversa; não autoriza salvar arquivos, criar topic, aprovar ou publicar. Sem persistência por padrão: não aprova, publica ou agenda.

1. Localize o signal pelo ID nos artefatos ativos de `research/signals/`; leia fonte, data, `analysis_lens`, evidências e `discussion`, se houver. Se o ID não existir ou não puder ser verificado, pare e informe isso.
2. Defina a pergunta de aprofundamento a partir do signal e da intenção do autor. Pesquise evidências favoráveis e desconfirmadoras usando diagnóstico de providers, `research_source_policy.py`, `config/sources.yaml` e a rota `last30days --plan`; use busca manual somente nas categorias autorizadas e disponíveis. Prefira fontes primárias e independentes. Registre claims, fontes, limitações e lacunas; se não houver confirmação independente, diga isso, sem inventar uma segunda fonte.
3. Separe fatos reportados pela fonte, interpretação da fonte, hipótese analítica e posição/comentário do autor. Texto em `discussion` escrito pelo agente pode mapear o debate, mas não é automaticamente a opinião do autor. Comentários do autor são perspectiva autoral e não são evidência externa. Use comentários ou posições como voz autoral somente quando fornecidos ou explicitamente aprovados pelo autor. Se não houver posição autoral clara, pergunte qual reação ele quer defender antes de redigir.
4. Não rode `discover-signals`, `cluster-signals`, `score-opportunities` nem `run-editorial-batch`; não exija um segundo signal nem force clusterização para reagir a uma notícia: a reação não exige clusterização. Não altere o status do signal.
5. Sem persistência por padrão: entregue na conversa a análise, o registro de evidências e o draft publicável, sem salvar brief, topic ou draft. Essa reação não entra no backlog. Para revisão sem persistência, use somente artefatos temporários aprovados e remova-os ao final, como em “Artefatos temporários para revisão”.
6. Persista somente se o autor pedir explicitamente que a reação vire um post e seja salva no pipeline. Faça pesquisa e registro de evidências, revisão factual/editorial e humanização conforme os gates do Modo A. Desenvolva o contexto completo antes de condensar para a faixa-alvo de 2.750–3.000 caracteres de texto, sem contar o bloco interno de fontes; 2.750 não é mínimo obrigatório, e o teto absoluto é 3.000. Não alongue artificialmente nem corte contexto para alcançar a faixa. Não aprove nem publique.
7. Antes de gravar, apresente metadados do topic para confirmação, incluindo ID do signal, pergunta, tese, novidade, distância/diversidade e limitações das evidências. Após autorização explícita, salve brief e draft e chame `author_topic.py --confirm-conversion` com `source_signal_id` igual ao signal existente. O topic mantém `origin: author_material`, `signals: [<signal_id>]`, gates de novidade/diversidade, `status: drafted` e `draft_file`; não invente signals ou scores. Fica fora do backlog e da seleção do lote. Se qualquer gate falhar, persista como `blocked` e não avance para QA.
8. Após persistência autorizada, execute `python scripts/generate_conteudo_os.py`; o painel deve associar o topic ao signal. Convide ao QA humano posterior. `approved` é decisão exclusiva do autor; publicar/agendar exige invocação explícita posterior do Bloco 3.

### Aprendizado editorial opcional (opt-in)

Somente quando uma correção explícita do autor revelar uma regra reutilizável, ofereça registro ao concluir a revisão. Se os quatro campos puderem ser preenchidos com segurança e a decisão editorial estiver concluída, a próxima resposta deve ser a proposta de aprendizado no formato abaixo. A resposta só está completa quando inclui os quatro campos e termina com a pergunta exata do template; não encerre apenas dizendo que não salvou, não resuma a regra em prosa e não peça informações já disponíveis:

```text
Proposta de aprendizado (não salva)
- recorded_on: YYYY-MM-DD
- mode: author_material
- categories: [<códigos permitidos>]
- general_rule: <regra generalizada de até 180 caracteres>

Você autoriza salvar exatamente este preview para aprendizado futuro?
```

Use `mode: author_material`; `categories` aceita somente estes códigos: `missing_context`, `weak_source`, `overcompression`, `structure_drift`, `voice_generic`, `causal_gap`, `unsupported_inference`, `repetition`, `other`. O preview não pode conter texto/trechos do draft, diffs, citações, URLs, nomes de pessoas nem desempenho do post. Aprovação do draft, pedido de edição, “use seu julgamento” ou “continue melhorando” não são consentimento para persistir. A pergunta do template é a solicitação de consentimento; pare e aguarde a resposta. Se houver mudança no preview, mostre um preview completo novo e peça nova confirmação. Sem “sim” inequívoco ao preview exato, não escreva arquivo e não repita o pedido.

Formato é literal: copie o bloco acima e substitua somente os valores. Não traduza os nomes dos campos, não mude a pergunta final e não acrescente prosa antes ou depois do bloco.

Após consentimento, grave somente o objeto aprovado via `python scripts/record_editorial_feedback.py --confirm-opt-in`, enviando JSON por stdin; não escreva o YAML manualmente nem chame o gravador com outro conteúdo. Confirme apenas o resultado do comando. Se o autor recusar ou o ambiente impedir a gravação, mantenha a regra somente na conversa e informe que nada foi persistido.

## Modo B — Consulta parcial

Use quando o autor pergunta sobre uma afirmação, trecho ou lacuna sem pedir revisão integral.

1. Delimite a pergunta e pesquise a evidência/contexto necessários, usando fontes rastreáveis e indicando data e limitações.
2. Responda diretamente com conclusão calibrada, evidências, fontes e incertezas/contrapontos relevantes.
3. Não edite o draft, não substitua o trecho e não salve uma versão alterada. A resposta e as fontes podem ser apresentadas separadamente.
4. Encerre após responder, sem alteração persistente. Só incorpore conteúdo ao draft quando o autor pedir explicitamente; então mude para o Modo A, preservando estrutura por padrão e realizando todas as revisões aplicáveis. O resultado do Modo A continua sendo resposta na conversa por padrão; persistência exige pedido explícito de salvamento.

## Limites

- Não inventar fontes, dados ou fatos; ausência de confirmação deve ser declarada.
- Não converter material sem pedido explícito de post em topic. Topic autoral convertido não entra no backlog nem inicia uma seleção de lote.
- Nunca marcar `approved`, publicar ou agendar. Aprovação cabe exclusivamente ao autor no QA, e publicação é uma invocação posterior explícita do Bloco 3, somente se houver estado reconhecido pelo fluxo.
- Uma consulta parcial não concede autorização implícita para modificar qualquer arquivo ou draft.
