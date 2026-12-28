# AGENTS.md — Contrato de Operação

## Projeto

Pipeline agentico manual de conteúdo para LinkedIn. Fluxo: frentes → sinais → debates → temas → oportunidades → tese → evidências → contexto do autor → post.

## Blocos

O pipeline opera em **três blocos lógicos**, executados em levas. Cada bloco tem fronteira nítida, saída persistente própria e é acionado por invocações específicas. **Um bloco não atravessa o outro.**

### Bloco 1 — Pesquisar e escolher (gera ideias e a fila)

- **Objetivo:** descobrir o que está acontecendo, agrupar em temas, pontuar e formar o backlog de oportunidades `ready_for_research`.
- **Skills (fluxo canônico):** `discover-signals` → `analyze-discussions` (opcional, sob demanda) → `cluster-signals` → `score-opportunities`.
- **Ferramenta de pesquisa do bloco:** skill `last30days` (primária).
- **Saídas persistentes:** `research/signals/signals_*.yaml` (signals `discovered`/`clustered`), `research/topics/topics_*.yaml` (temas `candidate` e depois `ready_for_research`), `content/backlog.md` (ranqueado por score) e `research/topics/conteudo_os.html` (**painel operacional navegável obrigatório, regenerado a partir dos artefatos atuais**).
- **Estado fim do bloco:** backlog com temas `ready_for_research` **e** o HTML de temas gerado. **O bloco 1 não gera posts.**
- **Painel operacional (obrigatório):** após persistir alterações relevantes em signals, topics, briefs, drafts ou estados, executar `python scripts/generate_conteudo_os.py`. O painel único agrega o trabalho ativo até `drafted`; YAMLs por leva continuam sendo o registro histórico. HTMLs datados existentes são preservados, e o gerador datado fica disponível apenas para reproduzir páginas históricas. O Bloco 1 termina com backlog e painel atualizados.
- **Pipe atual no painel:** `research/topics/conteudo_os.html` mostra apenas topics em `candidate`, `ready_for_research`, `researched` ou `drafted`, além de signals descobertos sem topic. Topics `blocked`, `duplicate`, `archived`, `approved` e `published` não aparecem como trabalho ativo. Uma revisita que passou pelos gates continua elegível e visível pelo seu status ativo.
- **Gate de novidade (obrigatório):** todo topic carrega `novelty` com `verdict` (`new` | `revisited` | `duplicate`). Revisitar tema só é permitido com **evento novo** (`new_case`) ou **delta declarado e verificado** (`delta` + `vs_published`). Topic `duplicate` ou sem `novelty` válido não entra no backlog nem no Bloco 2 — o gate é fail-closed (`novelty_gate.py`).
- **Gate forte de diversidade (obrigatório):** além de novidade, cada topic precisa passar pelo gate de distância/diversidade configurado em `config/scoring.yaml`. Comparar com topics publicados/arquivados e com os demais candidatos da leva, considerando mecanismo, contexto, ator e tipo de mudança — não só título, palavras ou pilar. Abaixo do mínimo, o topic é rejeitado para esta leva, fica fora de `ready_for_research`/backlog e nunca é promovido ao Bloco 2; anotar os topics próximos, dimensões coincidentes e razão. Não reverter, substituir nem reavaliar como elegível o mesmo topic rejeitado para completar a meta.
- **Meta de produção do Bloco 1:** formar **cinco topics distintos aprovados pelos dois filtros** (`novelty` e diversidade), para que o Bloco 2 possa gerar um draft por topic. Se houver menos de cinco, voltar à descoberta e buscar sinais novos; clusterizar novos candidatos e aplicar os mesmos filtros, sem afrouxá-los. Encerrar abaixo da meta somente se novas buscas não produzirem evidência suficiente; registrar a falta e a causa, sem preencher com candidatos rejeitados. O backlog pode manter 5–10 oportunidades elegíveis, mas a meta operacional da leva é cinco topics aprovados.

### Bloco 2 — Gerar o post (de tema a draft em revisão)

- **Objetivo:** transformar um tema `ready_for_research` em um **draft em revisão** (`drafted`), em lote, com checkpoints e falha isolada.
- **Entradas do Bloco 2:** `run-editorial-batch` é a entrada para topics `ready_for_research` do backlog, em lote, sem alteração de seu contrato de seleção/checkpoints. Quando o autor fornece material ou pede reação a um signal específico, usar a entrada alternativa `develop-author-material`: rascunho integral (pesquisa e revisão), consulta parcial (pesquisa e resposta sem editar draft; incorporação somente mediante pedido explícito) ou Modo C (aprofundamento de um signal + perspectiva/comentários do autor, sem exigir cluster). Modo B e Modo A sem pedido de conversão não criam topic; Modo C também não persiste sem autorização explícita.
- **Fluxo canônico por topic (em ordem obrigatória):** `research-topic` → `brief_review_gauntlet` → `write-post` → `critique-post` → `correction_gauntlet` → uma aplicação de `li-human-pt` no stage `humanize_gauntlet` → até três reviews críticos totais. O stage usa `review_scope: humanization` e aprova somente com coverage >=0.99, os 14 critérios em 10/10, nenhum hard failure e nenhum required fix pendente.
- **Contexto de leitor na criação:** aplicar `docs/guia-escrita.md`: especificar pesquisa, fonte, data e propósito quando disponíveis; identificar o tipo de agente/ator e sua tarefa; escrever parágrafos compreensíveis localmente sem pressupor conhecimento prévio. A humanização não pode cortar nem generalizar contexto, evidências ou detalhes narrativos necessários para remover marcas de LLM.
- **Conversão de material autoral para post:** quando o autor pedir explicitamente que um rascunho integral vire post, Modo A conclui pesquisa factual/evidencial, crítica, revalidação e aplicação de `li-human-pt`; depois cria um topic `origin: author_material` ligado ao mesmo arquivo por `draft_file`, passa por novidade/diversidade e inicia em `drafted`. No Modo C, após pedido explícito para transformar a reação em post e salvá-la no pipeline, o topic `origin: author_material` também registra `source_signal_id` e referencia o signal real em `signals`; passa pelos mesmos gates e inicia em `drafted`. Esses modos não acionam `discover-signals`, `cluster-signals` ou `score-opportunities`; a conversão autoral não roda busca de keywords nem inventa signals/scores, não entra no backlog, não conta para a meta de cinco e não executa `run-editorial-batch`/`write-post` de novo. O topic autoral segue ao QA humano normal; `approved` continua exclusivo do autor.
- **Fluxo alternativo de material autoral:** `develop-author-material` define três modos e seus gates. Modo A preserva títulos/ordem/tese por padrão. Modo C só começa com pedido explícito de reação a um signal existente; aprofunda evidências e contrapontos, trata comentários fornecidos ou aprovados pelo autor como perspectiva (não evidência) e não altera o status do signal. Modo A e Modo C respondem na conversa por padrão; persistir brief/draft/topic exige pedido explícito de conversão e salvamento. Na consulta parcial, pesquisar e responder com fontes sem edição, topic ou persistência; incorporação pedida explicitamente segue Modo A.
- **Saídas persistentes do lote de topics:** `research/briefs/topic_*.md`, `content/drafts/topic_*.md`, `runs/<run_id>/manifest.yaml` + `state.yaml`/`events.yaml`/`reviews/`. A entrada `develop-author-material` usa outputs conversacionais por padrão, conforme a exceção abaixo.
- **Contrato de tamanho:** desenvolver primeiro o raciocínio e contexto completos; buscar 2.750–3.000 caracteres no texto publicável, sem contar o bloco interno de fontes. 2.750 é alvo, não mínimo obrigatório nem gate: não alongar artificialmente texto completo. O teto absoluto continua em 3.000 caracteres. Não cortar contexto ou ideia central silenciosamente; se uma ideia central não couber, apresentar duas opções ao autor. No topic batch, `write-post` faz a elaboração contextual internamente, sem stage ou persistência adicional, e as críticas/revisões avaliam a versão publicável.
- **Estado fim do bloco:** draft em `content/drafts/` com status `drafted`. **O bloco 2 NÃO marca `approved`** — aprovação é decisão humana no QA. E não publica, agenda nem move o arquivo.
- Na entrada `develop-author-material`, Modo A sem conversão termina em resposta na conversa com draft `drafted`, convidando ao QA humano posterior; salva somente a pedido. Modo C sem conversão entrega análise e draft na conversa, sem persistir. Com conversão/salvamento explícitos, Modo A cria topic autoral em `research/topics/` já em `drafted`, vinculado por `draft_file`; Modo C também o vincula ao signal original por `source_signal_id` e `signals`. Ambos ficam fora do backlog e do arquivo HTML do Bloco 1. Consulta parcial segue sem topic, alteração ou persistência; incorporação pedida explicitamente segue Modo A.
- Para review do material autoral sem pedido de salvamento, qualquer artefato temporário usa diretório aprovado pelo host e `run_gauntlet(..., max_cycles=3, persistence_dir=None)` no escopo de humanização; bruto de `last30days` recebe `--save-dir` temporário. Remover os arquivos temporários ao fim; não escrever implicitamente em `content/drafts/`, `runs/` ou biblioteca pessoal.

### Bloco 2.5 — QA (revisão humana dos drafts)

- **Objetivo:** você ler cada draft e decidir: **aprovar** (com ou sem agenda), **pedir modificação**, ou **editar direto** e pedir ações ao agente.
- **Skill:** `qa-draft` (revisão humana guiada).
- **Entrada:** drafts em `content/drafts/` com status `drafted`; material autoral salvo sem conversão pode receber revisão textual, mas não aprovação/publicação/agendamento sem estado reconhecido. Material autoral convertido tem topic `origin: author_material` em `drafted` e segue o mesmo QA humano.
- **Saídas:**
  - **Aprovar** → marca `approved` no topic; o arquivo permanece em `content/drafts/` até a execução explícita do Bloco 3.
  - **Pedir modificação** → a instrução volta para correção (agente ajusta conforme pedido, repassa `li-human-pt` se pedido, revalida) e o draft permanece `drafted`.
  - **Editar direto** → você edita o arquivo e informa ações ao agente (ex.: rodar `li-human-pt`, ajustar limite de caracteres); o agente executa e o draft permanece `drafted` até você aprovar.
- **Estado fim do bloco:** drafts aprovados com marco `approved`.

### Bloco 3 — Publicar (texto aprovado para o LinkedIn)

- **Objetivo:** publicar ou agendar um post `approved` no LinkedIn usando a sessão logada do browser do OpenWork.
- **Skill único:** `publicar-linkedin`.
- **Entrada:** posts com marco `approved` e topic correspondente em estado `approved` que ainda estão em `content/drafts/`, incluindo topics `origin: author_material` convertidos explicitamente. **Não entra post que já foi agendado** (já moveu para `published/`).
- **Saída:** post publicado/agendado no LinkedIn; comentário `<!-- agendado: ... -->` registrado no arquivo; arquivo **movido literalmente** de `content/drafts/` para `content/published/` após a confirmação do agendamento/publicação.
- **Regra de slot (obrigatória):** todo agendamento cai em dia útil (seg-sex), na janela 10:00–12:00 (padrão 10:00) e no máximo 1 post por dia. Consultar slots e clusters livres com `scheduling_slots.py` antes de escolher; validar a agenda com `scheduling_registry.py --check` (fail-closed). Exceções (ex.: sábado) só valem se declaradas em `config/scheduling.yaml` com motivo — nunca silenciosas.
- **Sincronização do backlog (obrigatória):** publicar/agendar muda o status do topic para `published` no `topics_*.yaml`, o que torna obsoleto o bloco correspondente em `content/backlog.md`. Após a movimentação do arquivo, rodar `python scripts/sync_backlog.py --write` para prunar do backlog os topics que deixaram de ser `ready_for_research`. O gate `python scripts/sync_backlog.py --check` (exit 1 em divergência) é fail-closed e faz parte da conclusão do Bloco 3.
- **Estado fim do bloco:** publicado ou agendado com confirmação na lista; arquivo em `content/published/`; backlog sincronizado com o status real dos topics.

### Regras dos blocos

- **Fronteira rígida:** bloco 1 termina no backlog; bloco 2 termina em `drafted`; bloco 2.5 (QA) marca `approved`; bloco 3 termina no LinkedIn. Nenhum bloco chama o bloco seguinte automaticamente.
- **Pedidos sobre signals:** identificar o resultado pedido e avançar até o próximo gate útil dentro do escopo autorizado, sem parar em análise intermediária nem atravessar fronteiras dos blocos. Para um signal isolado, comparar com sinais relacionados e com o histórico pertinente sem processar a leva inteira. Tratar proximidade temática, novidade e diversidade como verificações distintas; nunca concluir `duplicate` só por assunto parecido ou status do topic. Se um gate impedir avanço, registrar a evidência e o motivo específico; não transferir ao autor pesquisa ou comparação que o agente pode executar.
- **Precedência da intenção atual:** o pedido humano mais recente define o escopo e prevalece sobre resumo de sessão, plano anterior e fila/checkpoint existente. Um checkpoint não é autorização. Se o pedido atual nomear ou limitar o trabalho a um signal, não chamar `run-editorial-batch next`, não processar topics não relacionados e não converter em post sem pedido; usar a rota de signal e somente o histórico pertinente. Iniciar ou retomar lote exige pedido explícito atual para executar/continuar o lote.
- **Relato de estado:** separar próxima ação indicada pelo runner, trabalho em curso de fato, artefato temporário e checkpoint persistido. `next` oferece a próxima ação, mas não prova que um executor começou; `.batch-tmp.*` não é brief/draft canônico. Só afirmar execução ativa enquanto a tarefa externa estiver ativa e só afirmar persistência quando houver evidência do runner/artefato canônico.
- **Operação em levas:** cada bloco é acionado por invocação explícita humana, quantas vezes necessário; não há automação do fluxo entre blocos.
- **Seleção no bloco 2:** a meta padrão é `--topics 5` — cinco topics distintos que passaram pelos gates de novidade e diversidade. Cada topic selecionado gera um draft; não há dois drafts do mesmo topic. `--topics 1 | N | all | id1,id2` continua aceito para seleção explícita, sempre apenas sobre temas `ready_for_research` que passem os dois gates. A fila congelada nunca inclui rejeitados nem usa substituições automáticas.
- **Entrada de material do autor:** `develop-author-material` é alternativa ao lote para texto/pergunta fornecidos pelo autor ou reação explicitamente solicitada a um signal. Modo B não seleciona topic. Conversão explícita do Modo A cria topic `author_material` diretamente em `drafted`; Modo C, após autorização explícita de conversão/salvamento, cria topic `author_material` em `drafted` ligado ao signal real. Ambos ficam fora do backlog do `run-editorial-batch` e não alteram o contrato de seleção/checkpoints do lote.
- **`approved` só é carimbado pelo humano (QA)**: o agente nunca marca `approved` por conta própria, nem no `run-editorial-batch`, nem no `write-post`.
- **Nunca** publicar/agendar dentro do bloco 2 (`run-editorial-batch` não chama `publicar-linkedin`).
- **Arquivamento sob pedido explícito:** quando você pedir para arquivar/limpar o pipe, executar primeiro `python scripts/archive_unapproved_topics.py` para mostrar o dry-run e, após validar o plano, `python scripts/archive_unapproved_topics.py --apply`. Arquivar todos os topics cujo status ainda não seja `approved` ou `published` (inclui `candidate`, `ready_for_research`, `researched`, `drafted`, `blocked` e `duplicate`), mover drafts associados para `content/arquived/`, preservar os YAMLs por leva como histórico e regenerar `conteudo_os.html`. Preservar topics `approved`/`published` e todos os signals. Nunca fazer essa limpeza automaticamente ao iniciar uma nova pesquisa ou apenas ao gerar o painel.

## Regras centrais

1. **Nunca começar por "sobre o que escrever?"** — começar por "o que está acontecendo?" e "onde existe debate?".
2. **Cada estágio do pipeline gera artefato persistente quando há persistência definida para ele** (signals, topics, backlog, briefs e drafts do lote). Exceção explícita: `.agents/skills/develop-author-material/SKILL.md` define que Modo A sem conversão e Modo C sem conversão entregam draft na conversa por padrão e só persistem a pedido; conversão explícita de Modo A cria topic autoral, e conversão/salvamento explícitos de Modo C criam topic autoral vinculado ao signal original, ambos sem entrar no backlog; Modo B termina em resposta com fontes, sem persistência; consulta com incorporação explícita segue Modo A.
3. **Pesquisa separada de redação no fluxo de topics**: `research-topic` entrega briefing estruturado a `write-post`, que não pesquisa. A exceção de material autoral é definida por `develop-author-material` e mantém seus gates próprios.
4. **LinkedIn é fonte complementar**, não principal.
5. **Posts**: seguir integralmente `docs/guia-escrita.md`, fonte única de escrita e preenchimento.
6. **Todo post passa por `li-human-pt`** antes de ser apresentado ao QA humano.
7. **Nunca inventar dados**: aplicar a regra de rastreabilidade definida em `docs/guia-escrita.md`.
8. **Toda fonte fica registrada no draft, nunca no texto publicado**: o bloco interno de fontes é delimitado por marcadores e removido no Bloco 3, conforme `docs/guia-escrita.md`.
8b. **Todo draft aprovado termina com 3 a 5 hashtags**, derivadas dos sinais indicadores do topic (pilares, mecanismo, novidade) — ver `docs/guia-escrita.md` seção 10b. Gerar com `hashtags.py`.
9. **Entrada de lote** — para executar uma rodada de um ou mais topics, usar `run-editorial-batch`; ele seleciona e congela a fila de `ready_for_research`, processa um topic por vez e persiste checkpoints.
10. **Política Gauntlet** — reviews sem scope mantêm gate legado `strict` (coverage >=0.99, todos os 14 critérios >=9/10, hard failures e feedback vazios). Briefs usam escopo `factual`: coverage, hard failures e critérios factuais relevantes (credibilidade, uso de evidências, risco de alucinação, rastreabilidade) bloqueiam. Crítica usa `editorial`: required fixes, coverage e hard failures bloqueiam; sugestões opcionais não geram ciclos. A humanização usa `humanization`: uma aplicação de `li-human-pt`, até três reviews totais e exatamente 10/10 nos 14 critérios; preferências de estilo não justificam required fixes. Todo review fornece os 14 números e o QA humano continua obrigatório.
11. **Falha isolada** — se um topic falhar, marcar somente esse item como `blocked`, persistir o checkpoint e continuar para o próximo item da fila; nunca liberar um item bloqueado para a etapa seguinte.
11b. **Recuperação excepcional de bloqueio** — `blocked` continua terminal no run original. Somente com autorização humana explícita, `editorial_batch_runner recover` pode criar um novo run ligado à origem, após validar checkpoint, prefixo canônico aprovado, status do topic, intents e evidências; a origem permanece byte a byte inalterada. A recuperação retoma no stage bloqueado, não relaxa `hard_failures` e mantém todos os gates normais. Nunca editar journals/estados manualmente nem recuperar por `prepare --recovered-from`.
11c. **Retry de contrato de review** — `review_retry` só pode ser devolvido depois do preflight somente de leitura de estado, ação, ciclo, artefato/caminho, journal e evidência órfã; não grava intent, review, checkpoint ou artefato. Manter o payload original e o artefato byte a byte, confirmar a mesma ação via `next` e pedir exatamente uma review nova. Se ela ainda for inválida ou o revisor estiver indisponível, bloquear; `review_block` com `hard_failures` explícitas nunca aceita review substituta. Erro operacional ou divergência de journal/intent exige parar para inspeção, sem retry nem `block`.
12. **Humanização obrigatória com `li-human-pt`** — todo post recebe uma única aplicação e depois passa por `humanize_gauntlet`, até três reviews totais. O revisor usa o contrato JSON compartilhado; `hard_failures`, coverage insuficiente, score abaixo de 10 ou required fix pendente bloqueiam a passagem. Preserve contexto, evidência, narrativa, criatividade e voz; as cinco notas e o veredicto da skill são estimativas diagnósticas e não substituem nem alteram os gates do Gauntlet.
13. **Contexto, coesão, clareza e completude**: aplicar o contrato editorial de `docs/guia-escrita.md`.
14. **Variação de abertura**: aplicar as regras de abertura e estrutura narrativa de `docs/guia-escrita.md`.

## Skills

Ver `mapa.md` — guia de todas as skills (objetivo, vínculo, invocação).

## Estrutura

- `config/` — frentes, sources, authors, scoring
- `research/signals/`, `research/topics/`, `research/briefs/` — artefatos de pesquisa
- `content/` — backlog, drafts, approved, published, arquived
- `memory/` — experiência, opiniões, estilo de escrita

## Organização de posts em content/

Cada arquivo de post fica em **exatamente uma** pasta de `content/`, e é **movido literalmente** (git mv / mv) quando o estado do fluxo evolui. As pastas refletem a **fase física no pipe**:

- `content/drafts/` — todo texto que o fluxo **gerou ou editou e ainda não foi agendado**. É a pasta de trabalho; um post pode sair daqui apenas para `published/` ou `arquived/`.
- `content/published/` — texto **já agendado ou com publicação disparada** no LinkedIn (fim do Bloco 3).
- `content/arquived/` — texto que você **descartou** do pipe (não será aproveitado). Só recebe arquivo por decisão explícita sua; começa e permanece vazia a menos que você descarte.
- `approved` é um **marco editorial lógico** (fim do Bloco 2.5), NÃO uma pasta de destino física. A aprovação humana marca o topic como `approved`; o arquivo permanece em `content/drafts/` até o Bloco 3 confirmar o agendamento ou publicação.

**Regra de movimentação:** quando um post muda de fase, o arquivo é movido fisicamente:
- **Agendar/publicar (Bloco 3)** → após a aprovação humana, move de `content/drafts/` para `content/published/` somente depois da confirmação no LinkedIn.
- **Descartar** → move de onde estiver para `content/arquived/` (apenas por decisão sua).

O histórico dos markers (`<!-- agendado: ... -->`) acompanha o arquivo. Em qualquer momento de consulta: `published/` = agendados/disparados, `drafts/` = os demais, `arquived/` = descartados, `approved/` = vazia.

## Segurança

- `.env` nunca vai para o git; credenciais nunca em chat, arquivos ou commits.
- Publicação usa apenas sessões já autenticadas (navegador do OpenWork, Chrome aberto via `agent-desktop` ou perfil próprio do Playwright). Nunca pedir, ler ou digitar credenciais.
- **Conta LinkedIn esperada:** leia somente `LINKEDIN_EXPECTED_ACCOUNT` do `.env`; não use `source .env` nem mostre o arquivo. Antes da primeira mutação em qualquer rota, compare por igualdade exata o nome da conta visível com o valor configurado, removendo apenas rótulos de interface como “Eu”. Se corresponder, prossiga sem pedir confirmação ao autor. Se divergir, a variável estiver ausente/vazia ou a conta não puder ser identificada, pare antes da mutação e peça intervenção humana. Nunca troque de conta ou perfil para contornar uma divergência.
- **Rota obrigatória de publicação:** `orca_browser → browser_native → agent_desktop → playwright_mcp → stop`.
  - `orca_browser`: primeiro, usar o navegador embutido do Orca via CLI, na aba/worktree do projeto. Detectar CLI, sessão e aba antes de agir; aplicar o gate da conta LinkedIn esperada acima antes da primeira mutação. Login ausente exige parar e pedir login manual na própria sessão Orca.
  - `browser_native`: navegador embutido exposto pelo harness do agente, distinto do Orca. Tentar quando Orca estiver indisponível ou falhar comprovadamente antes do envio. Ferramenta ausente ou renomeada na migração do OpenCode v2 é `unavailable`, não falha de mutação.
  - `agent_desktop`: usar a CLI `agent-desktop` no Chrome já aberto quando as rotas embutidas anteriores não estiverem disponíveis ou falharem antes do envio. Aplicar o mesmo gate da conta antes da primeira mutação. Ler a tela pela árvore de acessibilidade quando não houver screenshot.
  - `playwright_mcp`: último recurso de mutação, com perfil Chrome próprio e persistente, sem usar o CDP do OpenWork. Se a página abrir em login/`authwall`, parar com `auth_required` e pedir login manual na janela do Playwright; nunca tentar credenciais.
  - `playwright`: script CDP read-only, somente diagnóstico.
  - Só avançar na ordem após indisponibilidade ou falha comprovada antes do envio. Login necessário na rota Orca pede intervenção manual ali; resultado ambíguo após envio exige inspeção de estado e `fail_closed`, nunca fallback/repetição. O modo de visão (`native`, `image-analyzer` ou `accessibility_tree`) é ortogonal à cadeia.
- **Encerramento do navegador (obrigatório):** ao término de qualquer execução que tenha aberto o browser (Bloco 3 / `publicar-linkedin` ou tarefas de browser em geral), encerrar a sessão do browser: fechar as abas abertas pela tarefa; quando só restar a última aba (que a ferramenta não permite fechar), navegá-la para `about:blank`. Nunca deixar a página de trabalho (ex.: LinkedIn) aberta ao concluir.

## Estados de conteúdo

discovered → clustered → candidate → ready_for_research → researched → drafted → approved → published → archived

## Fonte única de escrita

Toda regra de escrita, preenchimento de conteúdo, completude narrativa, esqueleto, limites de tamanho, fontes e revisão vive em `docs/guia-escrita.md`. As skills `write-post`, `critique-post`, `qa-draft` e `run-editorial-batch` citam esse arquivo; não duplicar as regras em outros lugares.
