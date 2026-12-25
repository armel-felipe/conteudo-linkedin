# Conteúdo LinkedIn — Pipeline de inteligência de conteúdo

Pipeline agentico **manual** que transforma pesquisa em posts relevantes no LinkedIn, operado por você em **levas**. Você aciona cada etapa — e às vezes cada post dentro de uma etapa — de forma explícita; nada roda sozinho.

O projeto começa pelo que está acontecendo e onde existe debate, não por "sobre o que escrever".

## Modelo de 3 blocos

O pipeline é dividido em **3 blocos lógicos**. Cada bloco é uma fase com fronteira nítida, saída própria e invocação manual. Um bloco não chama o próximo automaticamente.

```text
┌────────────────────────┬──────────────────────────┬────────────────────────┐
│  BLOCO 1               │   BLOCO 2                │   BLOCO 3              │
│  Pesquisar e escolher  │   Gerar o post           │   Publicar             │
│                        │                          │                        │
│  sinais → temas        │  tema → brief → draft    │  aprovado → LinkedIn   │
│  → oportunidades       │  → draft em revisão      │  (publica ou agenda)   │
└────────────────────────┴──────────────────────────┴────────────────────────┘
   gera o backlog            gera draft em revisão        publica no LinkedIn
```

### Fluxo de ponta a ponta

```text
frentes → sinais → temas → oportunidades → brief → draft → aprovação humana → publicação/agendamento
```

## Bloco 1 — Pesquisar e escolher (gera ideias)

**O que faz:** descobre o que está acontecendo e onde há debate, agrupa em temas, pontua e monta o backlog de oportunidades prontas para virar post.

**Fluxo canônico do bloco:**

```
discover-signals → (analyze-discussions, opcional) → cluster-signals → score-opportunities
```

**Como operar (invocações que você faz no OpenWork):**

| Ação (leva) | Como invocar | O que acontece |
|---|---|---|
| Descobrir sinais | `Rode discover-signals para as sete frentes` | Coleta 20–50 sinais por frente e salva em `research/signals/signals_YYYY-MM-DD.yaml`. Usa a skill `last30days` como principal fonte. |
| Aprofundar um signal específico *(sob demanda, sem lote)* | `Analise o debate do signal X` | Compara esse signal com evidência e histórico pertinente e adiciona a discussão ao próprio signal; não processa a leva inteira nem cria post. |
| Agrupar em temas | `Rode cluster-signals` | Agrupa sinais do mesmo fenômeno em temas e salva em `research/topics/topics_YYYY-MM-DD.yaml`. |
| Pontuar o backlog | `Rode score-opportunities` | Dá nota 0–100 a cada tema, ordena o backlog em `content/backlog.md` e atualiza o painel operacional `research/topics/conteudo_os.html`. |

**Saída do bloco:** backlog com temas `status: ready_for_research` e painel operacional atualizado em `research/topics/conteudo_os.html`. YAMLs por leva continuam versionados; HTMLs datados existentes são preservados e podem ser reproduzidos pelo gerador histórico. **Este bloco não escreve posts.**

### Abrir artefatos pelo painel

O painel abre cada artefato no aplicativo adequado ao navegador em uso: no navegador integrado do Orca, o YAML ou Markdown abre como aba nativa do editor do Orca; em um navegador externo, abre no aplicativo padrão do macOS. Para isso, inicie o serviço local na raiz do projeto:

```bash
python scripts/conteudo_os_dashboard_server.py
```

Abra `http://127.0.0.1:8766/` no Orca (ou abra `research/topics/conteudo_os.html` em um navegador: a página redireciona para o serviço). Os botões de artefato validam o destino e enviam o pedido ao serviço; o painel continua aberto. O serviço escuta somente em `127.0.0.1`; mantenha o terminal aberto enquanto usa os botões e encerre com `Ctrl+C`.

## Bloco 2 — Gerar o post (de tema a draft em revisão)

**O que faz:** pega temas `ready_for_research` do backlog, pesquisa a fundo cada um, escreve o post, revisa e humaniza até virar um **draft em revisão** — em lote, com checkpoints e falha isolada (se um tema falha, os outros seguem).

**Skill única:** `run-editorial-batch`. Você não chama as etapas internas isoladamente numa rodada.

Um pedido sobre um signal específico não inicia nem retoma este lote. A fila/checkpoint existente é estado, não autorização; só execute `run-editorial-batch` quando o pedido atual solicitar um lote. Reação autoral ao signal é outra entrada (`develop-author-material`, Modo C) e não salva post sem pedido explícito de conversão/salvamento.

**Como operar (invocação):**

```text
Rode run-editorial-batch --topics 1            # só o melhor tema elegível
Rode run-editorial-batch --topics 5            # os 5 melhores
Rode run-editorial-batch --topics all          # todos os prontos
Rode run-editorial-batch --topics id1,id2      # temas específicos, nessa ordem
```

**Fluxo canônico por tema (executado pelo lote, em ordem obrigatória):**

```
research-topic → brief_review_gauntlet → write-post → critique-post
→ correction_gauntlet → li-human-pt (uma aplicação)
→ humanize_gauntlet (até três reviews críticos; gate 10/10)
```

- **research-topic** — pesquisa a fundo e gera o `research/briefs/topic_*.md` (fatos, números, argumentos dos dois lados, incertezas, fontes com URL e data).
- **brief_review_gauntlet** — gate: exige ≥2 fontes independentes e conexão com a experiência do autor.
- **write-post** — escreve o rascunho em `content/drafts/topic_*.md` seguindo o `docs/guia-escrita.md` (fonte única de regras editoriais: formato, esqueleto, leitor, completude narrativa, voz, termos operacionais e bloco interno de fontes). **Não pesquisa** — só usa o brief.
- **critique-post** — crítica o rascunho (clareza, originalidade, tom humano, risco de alucinação, clichês de IA…).
- **correction_gauntlet** — corrige o rascunho conforme a crítica.
- **li-human-pt + humanize_gauntlet** — uma única aplicação da skill oficial; até três reviews totais, contando o primeiro depois da aplicação e no máximo duas correções orientadas por feedback.

**Regras de escrita e conteúdo:** o `docs/guia-escrita.md` é a fonte única para formato, esqueleto, leitor, completude narrativa, voz, clareza de termos operacionais e preenchimento do bloco interno de fontes. As skills de bloco 2 referenciam esse guia; mudanças editoriais entram lá primeiro.

**Tamanho e desenvolvimento:** elaborar primeiro o argumento e contexto completos; só depois preparar o texto publicável buscando 2.750–3.000 caracteres, sem contar o bloco interno de fontes. 2.750 é alvo, não mínimo obrigatório nem gate; não alongar artificialmente um texto completo, e manter abaixo do alvo se mais texto não acrescentar valor. O teto absoluto permanece em 3.000 caracteres. Se uma ideia central não couber, apresentar duas opções ao autor, sem corte silencioso. No lote, `write-post` faz essa elaboração internamente, sem alterar stages, persistência, seleção `ready_for_research` ou checkpoints; crítica e revisões avaliam a versão publicável. `develop-author-material` é entrada alternativa para material fornecido pelo autor, sem topic/backlog; a resposta fica na conversa por padrão e eventual revisão usa temporários aprovados, `persistence_dir=None` e `--save-dir` temporário para dados brutos.

**Regras que valem para você ao operar o bloco 2:**

- Os gates gerais usam até **5 ciclos**; o `humanize_gauntlet` usa no máximo **3 reviews totais**. Reviews sem scope mantêm o gate legado `strict` (coverage ≥0.99, todos os 14 critérios ≥9/10, hard failures e feedback vazios). Briefs usam `factual`: coverage, hard failures e os quatro critérios factuais (credibilidade, uso de evidências, risco de alucinação, rastreabilidade das fontes) bloqueiam. Crítica usa `editorial`: required fixes, coverage e hard failures bloqueiam; sugestões opcionais não repetem ciclos. Humanização usa `humanization`: os 14 critérios precisam ser exatamente 10/10, coverage ≥0.99, sem hard failures ou required fixes pendentes. Uma escolha de estilo sem padrão de LLM demonstrável não é correção obrigatória. O revisor protege contexto, evidência, narrativa, criatividade e voz; a humanização não encurta nem generaliza para remover contexto necessário. As cinco notas e o veredicto de `li-human-pt` são diagnósticos. O QA humano permanece obrigatório. Falha → o tema vira `blocked` e **o lote segue para o próximo** (não para tudo).
- Há **checkpoints persistentes** em `runs/<run_id>/` a cada etapa — dá para retomar de onde parou.
- O lote **nunca publica nem agenda**. Ele termina em `drafted`.
- Só entram temas com `status: ready_for_research`.

**Saída do bloco:** draft em `content/drafts/` com status `drafted`. **Este bloco não marca `approved`** — a aprovação é decisão humana no QA (Bloco 2.5).

## Bloco 2.5 — QA (revisão humana dos drafts)

**O que faz:** você lê cada draft e decide — **aprovar**, **pedir modificação**, **editar direto** e pedir ações ao agente, ou **descartar**. A aprovação marca o topic como `approved`; o Bloco 3 é invocado explicitamente para agendar/publicar e só então mover o arquivo após a confirmação.

**Skill:** `qa-draft`.

**Entrada:** drafts em `content/drafts/` com status `drafted`.

**Como operar (invocação):**

```text
Revisa os drafts
Aprova o topic_X e agenda para amanhã às 9h
Ajusta o topic_X: passar li-human-pt / baixar para 1000 caracteres
Editei o topic_X direto; rode li-human-pt nele
Descarta o topic_X
```

**Resultados possíveis (as 3 ações esgotam o QA):**

- **Aprovar** → marca `approved`; o agendamento só é executado depois, por uma invocação explícita do Bloco 3.
- **Pedir modificação** → sua instrução volta para correção; o draft permanece `drafted` até você aprovar.
- **Editar direto** → você edita e informa ações ao agente; o draft permanece `drafted` até você aprovar.
- **Descartar** → move o arquivo para `content/arquived/`; sai do fluxo de aprovação.

**Saída do bloco:** drafts aprovados com marco `approved` (ainda em `drafts/`), ajustados (permanecem `drafted`) ou descartados (em `arquived/`).

## Bloco 3 — Publicar (texto aprovado para o LinkedIn)

**O que faz:** publica ou agenda um post aprovado no LinkedIn, usando a sessão já logada do browser do OpenWork. **Sem credenciais** — só a sessão do browser.

**Skill única:** `publicar-linkedin`.

**Como operar (invocação):**

```text
Publique content/drafts/topic_X.md agora
Agende content/drafts/topic_X.md para 2026-09-10 às 09:00 (horário de São Paulo)
```

**Entrada:** post em `content/drafts/` com marco `approved`. **Nunca** um post já agendado (que já moveu para `published/`).

**Saída:** post publicado ou agendado no LinkedIn, com confirmação visual na lista; o horário é registrado no arquivo como `<!-- agendado: ... -->`; o arquivo **move** de `content/drafts/` para `content/published/`. `approved` é marco editorial (não pasta) e `content/approved/` permanece vazia.

**Regras:**

- Cadeia de browser, em ordem obrigatória: **orca_browser → browser_native → agent_desktop → playwright_mcp → stop**. `orca_browser` usa primeiro o navegador embutido do Orca via CLI, isolado por worktree; `browser_native` é o navegador embutido exposto pelo harness do agente; `agent_desktop` opera o Chrome aberto por acessibilidade; `playwright_mcp` é o último recurso de mutação, com perfil Chrome próprio. O `playwright` (script CDP read-only) é só diagnóstico.
- O **modo de visão** é ortogonal à cadeia: `native` (o modelo lê o screenshot), `image-analyzer` (leitura delegada quando não há visão nativa ou ela falha) ou `accessibility_tree` (árvore de acessibilidade quando não há screenshot). O `image-analyzer` lê o screenshot de qualquer rota que tenha funcionado — não é um passo da cadeia.
- Se uma rota abrir o LinkedIn em login, a execução para com **`auth_required`** e pede login manual na mesma sessão/perfil; não usar outro perfil para contornar o login nem tentar credenciais.
- **Registrar** em cada execução a rota escolhida e o **motivo**: registro de rota, razão, resultado e evidência.
- A evidência visual ocorre na primeira rota e não é opcional; em mutação ambígua, pare em **fail-closed**, não repita.
- Agendar exige confirmar data e hora, refazer o horário após trocar a data, conferir prévia e confirmar em "Publicações agendadas".
- Nunca abrir um novo composer para reagendar uma publicação existente (evita duplicata) — use `Alterar agenda`.
- A aprovação editorial é feita no QA (bloco 2.5, skill `qa-draft`), separada da publicação (bloco 3).
- O timestamp só é registrado no arquivo aprovado depois da confirmação na lista, sem nova aprovação textual.
- **Sincronização do backlog (obrigatória):** publicar/agendar muda o status do topic para `published` no `topics_*.yaml` e torna obsoleto o bloco correspondente em `content/backlog.md`. Após mover o arquivo, rodar `python scripts/sync_backlog.py --write` e validar com `--check` (fail-closed). Sem isso, o Bloco 3 não está concluído.

## Estado dos artefatos do pipeline

```text
discovered → clustered → candidate → ready_for_research → researched
→ drafted → approved → published → archived
```

- `research/signals/` — os sinais (`discovered` → `clustered`)
- `research/topics/` — os temas e scores (`candidate` → `ready_for_research`)
- `content/backlog.md` — oportunidades ranqueadas
- `research/briefs/` — briefs de pesquisa
- `content/drafts/` — posts em elaboração (todo texto ainda não agendado, mantém-se aqui mesmo após o marco editorial `approved`)
- `content/published/` — posts já agendados ou com publicação disparada
- `content/arquived/` — posts descartados do pipe por decisão humana (começa vazia)
- `runs/` — estado, checkpoints, reviews e métricas das rodadas de lote

**Regra de movimentação:** cada post vive em **exatamente uma** pasta de `content/`. `approved` é um **marco editorial lógico** (fim do Bloco 2), não pasta física: o texto continua em `content/drafts/` até ser agendado. Ao mudar de fase, o arquivo é **movido literalmente** (git mv / mv): `draft → published` quando o Bloco 3 agenda/publica, ou `→ arquived/` quando você descarta o post. O histórico de markers (`<!-- agendado: ... -->`) acompanha o arquivo.

## Skills envolvidas e o que fazem

Cada skill é invocada por frase no OpenWork. O agente lê a skill e executa só aquela etapa.

| Skill | Bloco | O que faz | Quando invocar |
|---|---|---|---|
| `last30days` | 1 | Pesquisa o que se discute nos últimos 30 dias em Reddit, HN, YouTube, TikTok e mais | dentro do `discover-signals` (principal) |
| `discover-signals` | 1 | Descobre 20–50 sinais por frente e persiste em `research/signals/` | diariamente |
| `analyze-discussions` | 1 | Aprofunda o debate de um signal promissor | opcional, sob demanda |
| `cluster-signals` | 1 | Agrupa sinais em temas com pergunta central e tese | 2×/semana |
| `score-opportunities` | 1 | Pontua 0–100 cada tema, ordena o backlog e gera o HTML navegável de temas | 2×/semana |
| `run-editorial-batch` | 2 | Roda pesquisa → escrita → humanização em lote (gera drafts em revisão) | quando quiser gerar drafts |
| `qa-draft` | 2.5 | Revisão humana de drafts: aprovar, pedir modificação ou editar direto | depois do lote, antes de publicar |
| `research-topic` | 2 | Pesquisa a fundo e gera o brief | dentro do lote |
| `write-post` | 2 | Escreve o draft do post a partir do brief | dentro do lote |
| `critique-post` | 2 | Critica o draft antes dos ajustes | dentro do lote |
| `gauntlet-loop` | 2 | Validar tarefas com gates determinísticos e bloqueio fail-closed | revisão transversal |
| `li-human-pt` | 2 | Remove padrões identificáveis de escrita de LLM sem perder contexto, criatividade ou voz | uma aplicação, seguida do `humanize_gauntlet` (até 3 reviews, 10/10) |
| `publicar-linkedin` | 3 | Publica/agenda post aprovado no LinkedIn via browser logado | sempre após aprovação |
| `visao-nativa-primeiro` | — | Política visual (visão nativa antes de image-analyzer) | tarefas visuais |
| `orquestrador-runtime` | — | **LEGADO** — não usar no fluxo novo | nunca |

Consulte `mapa.md` para o objetivo, o vínculo e a invocação detalhados de cada skill.

## Pré-requisitos

- OpenWork/OpenCode com acesso a este workspace.
- Skill `last30days` disponível em `.agents/skills/last30days/`.
- Python 3.12+ para executar o engine do `last30days`.
- `PyYAML` para validar os arquivos YAML: `pip install pyyaml`.
- Sessão do LinkedIn já autenticada no browser do OpenWork — **somente** para o bloco 3.

### Configuração inicial

```bash
cp .env.example .env
```

O `.env` é local e nunca deve ser commitado. O `.env.example` traz o comando portátil da pesquisa `last30days`.

## Onde configurar o projeto

| Arquivo | Função |
|---|---|
| `config/frentes.yaml` | Frentes, prioridades, keywords e perguntas de pesquisa |
| `config/sources.yaml` | Fontes disponíveis e pesos |
| `config/authors.yaml` | Autores para acompanhar |
| `config/scoring.yaml` | Critérios e pesos do ranking |
| `memory/professional_experience.md` | Experiências que fundamentam os posts |
| `memory/opinions.md` | Opiniões e posições do autor |
| `memory/writing_style.md` | Voz, estrutura, tamanho e restrições de escrita |

> As memórias são rascunhos e devem ser revisadas por você antes de serem tratadas como definitivas.

## Sequência resumida por bloco

```text
Bloco 1: discover-signals → (analyze) → cluster-signals → score-opportunities  → backlog
Bloco 2: run-editorial-batch --topics N                                           → drafted
Bloco 3: publicar-linkedin                                                         → LinkedIn
```

O roadmap está em `docs/roadmap.md`. O guia completo das skills está em `mapa.md`. O contrato de operação está em `AGENTS.md`.

## Segurança

- Nunca commite `.env` ou credenciais.
- Não coloque tokens, cookies ou chaves de API em posts, briefs ou memória.
- A publicação usa somente a sessão já logada do browser do OpenWork.
