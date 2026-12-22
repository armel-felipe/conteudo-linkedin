# Mapa de Skills

> **Escrita e conteúdo:** a fonte única de regras editoriais é `docs/guia-escrita.md` (formato, esqueleto, leitor, completude narrativa, voz, clareza de termos operacionais e bloco interno de fontes). Skills e `AGENTS.md` referenciam esse guia; mudanças editoriais entram lá primeiro.

> **Tamanho:** buscar 2.750–3.000 caracteres no texto publicável, sem contar o bloco interno de fontes. 2.750 é alvo, não mínimo obrigatório nem gate; não alongar artificialmente texto completo. O teto absoluto é 3.000 caracteres. Desenvolver o argumento completo antes da condensação. No batch, isso acontece dentro de `write-post`, sem stage/persistência extra; material autoral é uma entrada separada, conversacional por padrão, sem persistência padrão e sem topic/backlog.

> **Reviews Gauntlet:** reviews sem scope são `strict` legado (14 notas >=9, coverage >=0.99, sem hard failures nem feedback). Briefs usam `factual` (gates factuais; estilo diagnóstico); crítica/humanização usam `editorial` (`required_fix` bloqueia, `optional_suggestion` não repete ciclo). Os 14 scores continuam obrigatórios; QA humano continua sendo gate.

Guia de todas as skills do projeto: objetivo, vínculo com o pipeline e como invocar.
Referenciado pelo `AGENTS.md`.

> **Blocos:** o pipeline opera em 3 blocos + 1 etapa de QA — **1 Pesquisar e escolher**, **2 Gerar o post (draft)**, **2.5 QA (aprovação humana)**, **3 Publicar**. Veja `AGENTS.md` (§Blocos) e `README.md`.

## Skills do pipeline (novas)

| Skill | Objetivo | Vínculo | Invocação |
|---|---|---|---|
| `discover-signals` | Encontrar sinais relevantes por frente (20-50/dia) | Etapa 1 do fluxo | "roda discover-signals" |
| `analyze-discussions` | Analisar um signal específico, aprofundando debate e histórico pertinente, sem processar a leva inteira | Etapa 1.5, sob demanda | "analisa o signal X" / "analisa o debate do signal X" |
| `cluster-signals` | Agrupar signals em temas | Etapa 2 (2x/semana) | "roda cluster-signals" |
| `score-opportunities` | Pontuar temas (0-100), gerar backlog e atualizar o painel operacional `research/topics/conteudo_os.html` (obrigatório) | Etapa 3 (2x/semana) | "roda score-opportunities" |
| `research-topic` | Pesquisa aprofundada → brief | Etapa 4 (ao publicar) | "pesquisa o topic X" |
| `write-post` | Escrever post a partir do brief + memória, seguindo `docs/guia-escrita.md` (fonte única de regras editoriais) | Etapa 5 (ao publicar) | "escreve o post do topic X" |
| `critique-post` | Criticar o draft antes da aprovação | Etapa 6 (ao publicar) | "critica o draft X" |
| `gauntlet-loop` | Validar uma tarefa nova em ciclos isolados com gates determinísticos e bloqueio fail-closed | Procedimento transversal de revisão | "roda o gauntlet da tarefa X" |
| `run-editorial-batch` | Selecionar e executar uma fila congelada de topics, sequencialmente, com checkpoints e bloqueio individual; checkpoint não autoriza retomada | Novo ponto de entrada para pesquisa e redação em lote; exige pedido atual explícito | "roda um lote editorial com --topics N" / "continua o lote run_X" |
| `develop-author-material` | Modo A: pesquisar e revisar rascunho integral, entregue na conversa por padrão; conversão explícita cria topic de origem autoral sem keywords/backlog. Modo B: consulta parcial com fontes, sem edição/persistência até pedido de incorporação. Modo C: reagir a um signal identificado, aprofundar evidências e contrapontos separando comentários do autor de evidência; conversa por padrão, sem persistência padrão, persistência somente com pedido explícito, linkando `source_signal_id` | Entrada alternativa do Bloco 2; topic de origem autoral passa novidade/diversidade e segue direto a `drafted` e QA, sem alterar o lote/backlog | "pesquisa e transforma este rascunho em post" / "confere esta afirmação e me responde sem mexer no draft" / "quero reagir ao signal X" |
| `qa-draft` | Revisão humana de drafts; material autoral salvo sem conversão pode receber revisão textual, enquanto topic `origin: author_material` com `draft_file` passa pelo QA normal | Bloco 2.5, após drafts persistidos e antes de eventual publicação | "revisa os drafts", "aprova o topic X", "ajusta o draft X" |

## Skills mantidas (existentes)

| Skill | Objetivo | Vínculo | Invocação |
|---|---|---|---|
| `last30days` | Pesquisar o que se discute nos últimos 30 dias (Reddit, HN, YouTube, etc.) | Ferramenta primária de pesquisa do `discover-signals` | "pesquisa last30days sobre X" |
| `publicar-linkedin` | Publicar/agendar conteúdo aprovado no LinkedIn via browser logado; topics autorais resolvem o arquivo por `draft_file`, não pelo stem. Cadeia de browser `orca_browser → browser_native → agent_desktop → playwright_mcp → stop`, com modo de visão ortogonal (`native`, `image-analyzer` ou `accessibility_tree`); registrar motivo, resultado e evidência, com fail-closed | Etapa final operacional, separada da aprovação editorial e do lote (`run-editorial-batch` não publica nem agenda) | "publica content/drafts/X.md amanhã às 10h" |
| `visao-nativa-primeiro` | Política visual: visão nativa antes do fallback ao image-analyzer | Transversal (tarefas visuais) | Seguir sempre em tarefas visuais |
| `li-human-pt` | Limpar padrões identificáveis de escrita de LLM e preservar contexto, criatividade, voz e narrativa | Skill oficial; uma aplicação seguida por `humanize_gauntlet` (até três reviews, gate 10/10), antes do QA | "revisa com li-human-pt" |
| `orquestrador-runtime` | Orquestrador do pipeline editorial antigo | LEGADO — fora do fluxo novo | Não invocar |

## Notas

- `li-human-pt` é a skill oficial do projeto e tem cópia local em `.agents/skills/li-human-pt/`; a versão global fica em `~/.agents/skills/li-human-pt/`.
- Pedido sobre um signal não retoma lote existente. `next` apresenta a próxima ação; não comprova execução externa nem persistência. Arquivos `.batch-tmp.*` são temporários, não artefatos canônicos.
- No lote editorial, a skill é aplicada uma vez no primeiro ciclo de `humanize_gauntlet`; os retries corrigem somente `required_fix` acionáveis. Os 14 critérios precisam ser exatamente 10/10, coverage >=0.99 e sem hard failures. As cinco notas e o veredicto são estimativas diagnósticas.
- `orquestrador-runtime` foi mantida na pasta, mas o fluxo novo é manual (sem orquestrador).
