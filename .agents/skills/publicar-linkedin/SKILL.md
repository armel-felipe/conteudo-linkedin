---
name: publicar-linkedin
description: Use quando um post em content/drafts/ tiver marco aprovado (approved) e precisar ser publicado ou agendado no LinkedIn pelo browser do OpenWork já logado, sem credenciais. Após confirmar o agendamento, move o arquivo para content/published/.
---

# Publicar no LinkedIn (navegação assistida)

## Overview

Core principle: levar conteúdo APROVADO (marco lógico `approved`) de `content/drafts/` ao LinkedIn via browser do OpenWork já logado, sem nova aprovação de texto e sem credenciais. A aprovação é decidida no QA (`qa-draft`); esta skill é a invocação explícita do Bloco 3 que executa o agendamento/publicação.

## Quando Usar / Quando NÃO Usar

- Usar: post em `content/drafts/` com marco `approved` pronto para LinkedIn, envio "agora" ou agendado (dia/horário), e mover para `content/published/` após confirmação.
- NÃO usar: conteúdo que ainda não tem marco editorial `approved` (ex.: drafts em revisão), anexo automático de imagem (roadmap futuro), publicações corporativas/múltiplas contas.

## Invocação (opção A — por argumento)

- "Publica content/drafts/<arquivo>.md agora"
- "Publica content/drafts/<arquivo>.md amanhã às 9h"
- Validar que o arquivo existe em `content/drafts/`, tem marco `approved` e resolve para um topic em `status: approved` (via `draft_file` para topics autorais).

## Fluxo (passos numerados)

1. Localizar arquivo em `content/drafts/` e **sempre resolver o topic pelo `draft_file`** para topics `origin: author_material`; para topics legados sem `draft_file`, manter o vínculo por stem. Exigir associação única, topic correspondente em `approved` e marco `<!-- approved -->` no arquivo; se faltar ou estiver ambíguo/desatualizado, parar.
2. Ler o arquivo Markdown, **remover integralmente o bloco interno de fontes** (delimitado por `<!-- fontes: registro interno, nao publicar -->` e `<!-- fim do bloco de fontes -->`) e converter o restante para texto LinkedIn (opção B): remover `# ` de título, converter/remover `**`/`__`/`*` sem vazar literal, manter quebras de linha, emojis e hashtags (`#palavra` preservadas).
3. **Detectar a rota disponível antes de agir.** A cadeia é `orca_browser → browser_native → agent_desktop → playwright_mcp → stop`.
   - Antes da primeira mutação em qualquer rota, leia somente `LINKEDIN_EXPECTED_ACCOUNT` do `.env`; não use `source .env` nem mostre o arquivo. Compare por igualdade exata o nome da conta visível com o valor configurado, removendo apenas rótulos de interface como “Eu”. Se corresponder, prossiga sem pedir confirmação ao autor. Se divergir, a variável estiver ausente/vazia ou a conta não puder ser identificada, pare antes da mutação e peça intervenção humana. Nunca tente outra conta/perfil para contornar a divergência.
   - Primeiro verificar se o Orca CLI, a sessão e a aba embutida do worktree estão acessíveis. Usar `ORCA tab current/list`, `ORCA tab create`/`goto`, `ORCA snapshot` e os comandos de interação da página; aplicar o gate da conta acima antes da primeira mutação. Registrar `orca_browser: unavailable` se CLI/sessão/aba não estiverem disponíveis; isso não é falha de mutação.
   - Se o Orca abrir o LinkedIn em login/authwall, parar com `auth_required` e pedir login manual nessa sessão Orca; não trocar de perfil para contornar login.
   - Se `browser.open_url`/`browser_observe` existirem, usar essa rota em seguida quando Orca estiver indisponível ou falhar antes de qualquer envio; guardar `browser_url` e `target_id` e capturar screenshot.
   - Se as ferramentas do navegador embutido do harness não existirem ou tiverem sido renomeadas na migração do OpenCode v2, registrar `browser_native: unavailable` e seguir para `agent_desktop`; isso não é falha de mutação.
4. **`agent_desktop`:** usar a CLI `agent-desktop` no Chrome já aberto somente quando Orca e `browser_native` estiverem indisponíveis ou falharem antes do envio. Aplicar o gate da conta antes da primeira mutação. Usar a árvore de acessibilidade (`snapshot`/`find`/`get`) quando não houver screenshot; não inferir posições sem observação.
5. Se o modelo não tiver visão nativa e houver screenshot, invocar `image-analyzer` com `reason: no_native_vision`; se a visão nativa falhar, usar `native_failed`. Sem screenshot, registrar `vision: accessibility_tree` com `reason: screen_recording_denied` ou `no_screenshot_support`.
6. **`playwright_mcp` como último recurso de mutação:** usar o MCP com perfil Chrome próprio e persistente, sem apontar para o CDP do OpenWork. Se a página abrir em login ou `authwall`, parar com `auth_required`, informar que é preciso fazer login manual uma vez na janela do Playwright e não tentar credenciais.
   - Ao trocar de rota, capturar snapshot/screenshot novos, redescobrir os controles e usar somente referências geradas pela rota atual. Referências do CUA, do agent-desktop e do Playwright não são intercambiáveis.
   - Se a ação anterior puder ter sido enviada, inspecionar o estado antes de qualquer mutação; não repetir por outra rota.
7. **Playwright CDP de diagnóstico** (`npm run linkedin:check` ou `node scripts/linkedin_browser_check.js`) é read-only. Não o confundir com o Playwright MCP nem usá-lo para clicar, preencher ou agendar.
8. Se uma ação puder ter sido enviada ou o resultado for incerto (`mayHaveChangedState: true`, timeout após envio ou equivalente), primeiro inspecionar a confirmação e o agendamento existente pelo fluxo visual descrito em "Verificação pós-agendamento". Não repetir a mutação por outra rota; se o estado continuar ambíguo, aplicar `fail_closed`.
9. Colar o conteúdo no campo de texto.
10. Aplicar agendamento:
   - Envio "agora": colar conteúdo, PAUSAR antes do clique final, informar que a pessoa pode anexar imagem manualmente, e aguardar o comando para concluir.
   - Agendado: abrir o seletor de agendamento e preencher data/hora conforme o caso (ver "Agendamento — detalhes").
11. Verificar o agendamento (ver "Verificação pós-agendamento").
12. Somente depois da verificação, registrar o agendamento no arquivo e atualizar o `draft_file` para o caminho em `content/published/` no topic correspondente (ver "Registro do agendamento"). O `topic_id` e o nome do arquivo permanecem iguais.

## Conversão Markdown → texto LinkedIn (OBRIGATÓRIA, antes da colagem)

O LinkedIn NÃO renderiza Markdown. Marcação crua colada vira literal na postagem. NUNCA cole o texto com `**`, `__`, `*` de ênfase, nem com `# ` de título como estão no arquivo. Hashtags (`#palavra`) são a ÚNICA exceção e devem ser preservadas. Siga a Opção B:

Como distinguir `# Título` de `#hashtag` (CRITÉRIO):

- Regra universal e binária: **qualquer sequência de `#` seguida de espaço é REMOVIDA inteira; qualquer `#` colado diretamente à palavra (sem espaço) é MANTIDO** — independente de posição na linha.
- Exemplos: `# Título`, `## Subtítulo`, `### Seção` → remova a sequência inteira de `#` (viram texto normal). `#gestao`, `#IA` → preservados como hashtag.
- Não há exceção: um `#` (ou run de `#`) é uma coisa ou outra, decidida pelo que vem depois — espaço (remove tudo) ou palavra (mantém).

Regras de conversão por elemento:

- Sequência de `#` seguida de espaço (qualquer posição): REMOVER todos os `#`. Manter o texto como normal, SEM caixa alta automática — preserve exatamente como está no arquivo, a menos que a pessoa peça explicitamente para mudar.
- `**texto**` / `__texto__`: REMOVER os asteriscos/sublinhados e MANTER apenas `texto`. O conteúdo negritado fica como texto comum — não tente "reproduzir" o negrito, pois o LinkedIn não aceita.
- `*item*`: remover os asteriscos; manter o `-`/`•` de lista se o arquivo já usar.
- Links `[texto](url)`: manter apenas `texto` (ou o `texto (url)` se a pessoa quiser expor o link).
- Manter quebras de linha, parágrafos, emojis e hashtags como estão.

Checklist antes de colar:
- [ ] Nenhum `**`, `__` ou `*` de ênfase restante no texto.
- [ ] Nenhuma run de `# ` de título restante (hashtags `#palavra` devem permanecer).
- [ ] `[texto](url)` virou texto legível.
- [ ] Linhas, emojis e hashtags preservados.

Regra prática: se o texto colado ainda contém `**`, `__` ou uma run de `# ` de título, você errou a conversão — corrija antes de prosseguir.

## Ponto de espera (único)

- Texto em `content/drafts/` com marco `approved` já está aprovado → NÃO pedir nova confirmação textual.
- Envio "agora": PAUSA obrigatória para anexo manual de imagem; concluir só ao receber comando.
- Agendado: não há nova aprovação textual; a validação visual do resumo, da prévia final e da entrada em "Agendamento realizado (N)" é obrigatória antes de registrar sucesso.

## Agendamento — detalhes

O seletor de agendamento do LinkedIn é um popover com campos de data e hora. Erros comuns: clicar em "amanhã" mas deixar a hora no padrão, ou preencher a data mas não confirmar o valor antes de clicar em "Agendar".

### Regra de slot (obrigatória)

Todo agendamento deve cair em um **slot válido**, conforme `config/scheduling.yaml`:

- **Dias:** segunda a sexta. Fins de semana não são slots válidos.
- **Horário:** padrão **10:00**, podendo oscilar até **12:00** (janela 10:00–12:00, granularidade de 30 min).
- **Limite:** no máximo **1 post por dia**.

Antes de escolher data e hora, consultar os slots livres e clusters:

```bash
# slots livres e clusters de dias consecutivos
python scheduling_slots.py --from 2026-09-23 --to 2026-10-16 --clusters

# validar um slot específico antes de agendar
python scheduling_slots.py --validate 2026-09-25T10:30
```

Um **cluster** é uma sequência de dias úteis livres e consecutivos (fim de semana não quebra o cluster: sexta e segunda são consecutivos). Preferir o cluster mais longo quando houver vários posts a agendar.

Depois de agendar, validar a agenda inteira contra a regra:

```bash
python scheduling_registry.py --check
```

Esse gate falha (exit 1) se houver conflito de horário, conflito de conteúdo, mais de um post no mesmo dia ou agendamento fora da regra de slot.

### Exceções declaradas

Uma exceção à regra (ex.: agendar num sábado) **nunca é silenciosa**: precisa ser declarada em `config/scheduling.yaml`, com `topic_id`, `date` e `reason`. Sem a entrada, o gate falha. Exceção vale apenas para o topic e a data declarados.

- **Seleção explícita obrigatória**: escolher a data solicitada e preencher a hora solicitada; nunca aceitar silenciosamente os valores padrão.
- **Hoje mais tarde** (ex.: "hoje às 18h"): selecionar explicitamente a data de HOJE e o horário desejado.
- **Outro dia** (ex.: "amanhã às 9h"): selecionar explicitamente o dia correto e o horário desejado.
- **Ao mudar a data**: selecionar novamente o horário, inclusive quando o horário desejado for o mesmo de antes; depois confirmar os dois valores.
- **Antes de "Avançar"**: fazer um resumo visual e confirmar que data e hora exibidas correspondem exatamente ao pedido.
- **Antes de "Agendar"**: confirmar visualmente a prévia final e o conteúdo correto; se qualquer valor não bater, corrigir antes de agendar.
- Se o seletor não abrir ou os campos não aparecerem, parar e informar — não tentar agendar "às cegas".

### Reagendamento

Para uma divergência pós-agendamento, localizar a publicação existente na lista de publicações agendadas e usar exatamente `... → Alterar agenda`. Nunca criar duplicata nem abrir um compositor novo para corrigir uma publicação existente. Depois de alterar a agenda, repetir a seleção explícita da data e do horário, incluindo selecionar novamente o horário após mudar a data, o resumo visual antes de "Avançar", a prévia final antes de "Agendar" e a verificação na lista.

## Registro do agendamento

Antes de registrar, preencher `docs/schemas/linkedin-scheduling-checklist.yaml`. O gate é literal e fail-closed: `scheduled_list_confirmed` (nome legado do campo; significa que a entrada foi confirmada na aba "Agendamento realizado (N)" pelo fluxo visual acima) e `timestamp_registered` devem ser booleanos `true`, nunca strings truthy como `"pass"` ou `"fail"`. O receipt deve ser válido, `summary_confirmed` e `confirmation_received` devem estar confirmados, `requested_timestamp` e `displayed_timestamp` devem ser não vazios e exatamente iguais, e `failure_state` deve ser `null`. Se qualquer estado for `not_run`, `simulated`, `blocked` ou falho, não registrar o timestamp.

Após agendar com sucesso, anotar no arquivo do post (em `content/drafts/<arquivo>.md`) um bloco no final:

```markdown
<!-- agendado: 2026-09-01T09:00 America/Sao_Paulo -->
```

- Usar o dia/horário EXATO que foi preenchido no LinkedIn.
- Se o arquivo já tiver um bloco `<!-- agendado: ... -->` anterior, substituir pelo novo.
- Isso garante rastreabilidade de "o que está agendado para quando" sem depender de memória de conversa.
- Registrar também `status: published` e o novo `draft_file: content/published/<arquivo>.md` no topic YAML correspondente, usando o `topic_id` resolvido pela associação original. O nome do arquivo permanece igual; só a pasta e o caminho apontado por `draft_file` mudam.

## Movimentação do arquivo (OBRIGATÓRIA após confirmação)

A confirmação da entrada correspondente em "Agendamento realizado (N)" conclui a publicação/agendamento do arquivo. Nesse momento, **mover literalmente** o arquivo de `content/drafts/` para `content/published/`:

```bash
git mv content/drafts/<arquivo>.md content/published/<arquivo>.md
# caso o arquivo não esteja rastreado (não versionado), usar `mv` simples:
# mv content/drafts/<arquivo>.md content/published/<arquivo>.md
```

- O bloco `<!-- agendado: ... -->` registrado acima **acompanha o arquivo** na movimentação (fica em `content/published/<arquivo>.md`).
- Para topics `origin: author_material`, o nome do arquivo permanece igual; o `draft_file` muda de `content/drafts/` para `content/published/`, preservando o mesmo `topic_id`. Nunca deduzir o ID pelo stem quando houver associação explícita.
- A aprovação editorial é um marco lógico (`approved`), não uma pasta: o post vem de `content/drafts/`, nunca de `content/approved/`.
- O estado correto de cada pasta é sempre: `drafts/` = posts ainda não agendados; `published/` = posts já agendados ou com publicação disparada; `arquived/` = descartados (decisão humana); `approved/` = vazia.
- Um arquivo de post vive em **exatamente uma** pasta de `content/` por vez.

## Encerramento do navegador (OBRIGATÓRIO ao término)

Ao concluir a tarefa (agendamento/publicação confirmado, ou encerramento por falha), **encerrar a sessão do browser**:

1. Fechar cada aba aberta pela tarefa.
2. Quando só restar a última aba (a ferramenta não permite fechar a última), **navegá-la para `about:blank`**.
3. Nunca deixar a página de trabalho (ex.: LinkedIn) aberta ao concluir.

```text
scheduled_list_confirmed (entrada conferida em "Agendamento realizado") → timestamp_registered → move_file → browser_session_closed
```

O encerramento do navegador é tão obrigatório quanto a verificação da entrada em "Agendamento realizado (N)" e a movimentação do arquivo; a tarefa só está concluída depois dele.

## Sincronização do backlog (OBRIGATÓRIA após a movimentação)

Publicar/agendar muda o status do topic para `published` no `research/topics/topics_*.yaml`, o que torna obsoleto o bloco correspondente em `content/backlog.md`. Depois de mover o arquivo para `content/published/`, sincronizar o backlog:

```bash
python scripts/sync_backlog.py --write   # pruna do backlog os topics que deixaram de ser ready_for_research
python scripts/sync_backlog.py --check   # gate fail-closed: exit 1 se ainda houver divergência
```

O `--check` faz parte da conclusão do Bloco 3: se ele falhar, o backlog não está sincronizado e a tarefa não terminou.

Sequência de conclusão:

```text
scheduled_list_confirmed (entrada conferida em "Agendamento realizado") → timestamp_registered → move_file → sync_backlog → browser_session_closed
```

## Protocolo browser dry-run (rodadas 4 e 5)

Quando a finalidade for produzir evidência sem mutar o LinkedIn, executar
somente a sequência abaixo:

1. Abrir o seletor de data/hora sem confirmar publicação ou alteração.
2. Selecionar explicitamente a data solicitada.
3. Selecionar novamente o horário solicitado.
4. Confirmar visualmente o resumo exibido contra o pedido.
5. Registrar `blocked_before_advance` e parar antes de `Avançar`.

O dry-run não pode conter `advance`, `schedule`, `confirmation`,
`scheduled_list_confirmed` ou `timestamp_registered`. Criação, publicação,
agendamento, exclusão e alteração de publicação não foram executados por
segurança. Para uma publicação existente, é permitido apenas inspecionar o
caminho `... → Alterar agenda`; não confirmar uma segunda mudança.

### Estados de evidência

Cada cenário deve declarar exatamente um estado: `real_non_destructive`
(browser observado sem mutação), `real_existing_post` (somente caminho da
publicação existente), `simulated` (contrato/teste, sem alegação de browser) ou
`not_run` (não executado por segurança ou indisponibilidade). Um receipt de
dry-run não pode declarar confirmação, presença na lista ou timestamp
registrado.

## Verificação pós-agendamento

Verifique o agendamento pela interface como uma pessoa navegando no LinkedIn:

1. Na página do LinkedIn, clique em **Começar publicação**.
2. No compositor, clique no **ícone do relógio** (o mesmo usado para abrir o agendamento depois de colar o conteúdo).
3. No modal de agendamento, clique na aba **Agendamento realizado (N)**. O número entre parênteses indica quantos agendamentos já existem.
4. Localize a entrada do post e confira visualmente **o dia, o horário e um trecho do texto**. O trecho deve corresponder ao conteúdo que acabou de ser agendado; dia e horário devem corresponder exatamente ao pedido.

Só marque `scheduled_list_confirmed: true` se a entrada correspondente estiver visível e os três itens (texto, data e hora) baterem. Se a aba não mostrar uma entrada correspondente, o texto não permitir identificar o post, ou data/hora divergirem, pare, não repita o agendamento e informe o resultado observado. Não use o aviso/toast pós-envio nem um link chamado "Ver publicações agendadas" como substituto desta verificação.

## Visão e rota de interação

O contrato compartilhado está em `docs/browser-route-contract.md`. A cadeia de
browser é sequencial e o modo de visão é ortogonal a ela:

```text
orca_browser → browser_native → agent_desktop → playwright_mcp → stop
```

1. Verificar primeiro o Orca CLI, a sessão e a aba do worktree. Usar o navegador embutido do Orca; se estiver indisponível ou falhar antes do envio, registrar o motivo e tentar o navegador embutido do harness (`browser_native`).
2. Usar visão nativa para resumir conteúdo, data, hora, botões e prévia a partir do screenshot; os cliques devem seguir a localização visual confirmada.
3. Sem visão nativa, delegar ao `image-analyzer` (`no_native_vision` ou `native_failed`). Sem screenshot, usar a árvore de acessibilidade do `agent-desktop` e registrar `vision: accessibility_tree` com o motivo da limitação. O modo de visão não é uma rota de browser.
4. Usar **`agent_desktop`** no Chrome aberto somente quando Orca e `browser_native` não estiverem disponíveis ou falharem antes do envio. Aplicar o gate `LINKEDIN_EXPECTED_ACCOUNT` antes da primeira mutação. A CLI opera por acessibilidade e não lê credenciais.
5. Usar **`playwright_mcp`** com perfil Chrome próprio somente se o Chrome externo não puder ser usado. Se aparecer login/`authwall`, parar com `auth_required` e pedir login manual na janela do Playwright; não tentar credenciais.
6. Ao trocar de rota, capturar screenshot/snapshot novos, redescobrir os controles e usar somente refs dessa rota. Cada clique, preenchimento e tecla continua sujeito à confirmação do browser.
7. Se uma ação puder ter sido enviada ou o resultado for incerto, inspecionar o estado antes de qualquer mutação. Não repetir por outra rota; persistindo ambiguidade, aplicar `fail_closed`.
8. O script **Playwright read-only** (`npm run linkedin:check` ou `node scripts/linkedin_browser_check.js`) serve só para diagnóstico; não é o Playwright MCP e nunca é rota de mutação.
9. Se nenhuma rota de mutação segura funcionar ou a imagem estiver ilegível, registrar `stop`, relatar a limitação e não inferir o estado da tela.

Cada execução deve preservar a operação, alvo, rota tentada, rota efetiva, modo de
visão (`native`, `image-analyzer` ou `accessibility_tree`), resultado, razão de
fallback visual (`no_native_vision`, `native_failed`, `screen_recording_denied` ou
`no_screenshot_support`) e, quando houver, razão de fallback de rota (por exemplo,
CUA indisponível ou falhou sem despacho), evidência de verificação e classificação
final. Para publicar, agendar, reagendar
ou excluir, confirmar alvo e intenção antes do envio; após o envio, verificar o
estado independente. Em `ambiguous_mutation`, aplicar fail-closed: não repetir,
não avançar e nunca abrir um novo composer.

Siga `.agents/skills/visao-nativa-primeiro/SKILL.md` como protocolo complementar para a visão nativa.

### Contrato comportamental

Uma execução válida usa estes eventos na ordem indicada; `orca_browser_attempt`,
`agent_desktop_attempt`,
`playwright_mcp_attempt` e `playwright_attempt` só aparecem depois da tentativa
visual e na ordem da cadeia:

```text
approved_file → markdown_converted → browser_attempt → screenshot → visual_route → date_selected → time_selected → summary_confirmed → advance → final_preview_confirmed → schedule → confirmation → scheduled_list_confirmed (modal "Agendamento realizado") → timestamp_registered
```

O screenshot é obrigatório quando a rota oferece screenshot; sem essa permissão, use `accessibility_tree` e registre o motivo. As rotas são `orca_browser`, `browser_native`, `agent_desktop`, `playwright_mcp`, `playwright` e `stop`: `orca_browser` é a primeira tentativa; `browser_native` vem em seguida; `agent_desktop` e `playwright_mcp` mantêm a ordem de fallback atual; `playwright` é read-only e só diagnóstico; `stop` encerra quando não há rota de mutação segura disponível. Registre todas as rotas tentadas quando houver fallback. O modo de visão (`native`, `image-analyzer` ou `accessibility_tree`) é registrado à parte da rota.

Para reagendamento, a sequência é `existing_post_menu → alter_schedule → date_selected → time_selected`. O fluxo não contém `new_composer`: divergências usam a publicação existente.

## Credenciais e autenticação

- NUNCA guardar/ler e-mail, senha, token ou cookie. Usar apenas a sessão já logada do browser.
- Se qualquer rota abrir o LinkedIn em tela de login, `authwall` ou “Entrar”, classificar como `auth_required`, parar antes de qualquer mutação e informar exatamente o que fazer:
  - `agent_desktop`: fazer login manualmente no Chrome aberto e reaplicar o gate da conta antes de repetir.
  - `orca_browser`: fazer login manualmente na sessão do Orca e reaplicar o gate da conta antes de repetir.
  - `playwright_mcp`: fazer login uma vez na janela do Chrome controlada pelo Playwright; o perfil próprio persiste para as próximas execuções.
- Não tratar `auth_required` como falha genérica, `ambiguous_mutation` ou motivo para tentar outra conta.
- Após qualquer login manual, antes de retomar qualquer fluxo ou mutação, releia o nome da conta visível e reaplique o gate da conta: compare por igualdade exata com `LINKEDIN_EXPECTED_ACCOUNT`, removendo apenas rótulos de interface como “Eu”. Se corresponder, prossiga sem pedir confirmação ao autor. Se divergir, a variável estiver ausente/vazia ou a conta não puder ser identificada, pare e peça intervenção humana; nunca troque de conta ou perfil para contornar a divergência.

## Erros comuns (Common Mistakes)

 - Colar Markdown cru (`**`, `__`, `*`, `# ` de título) — deve converter antes; hashtags `#palavra` são preservadas e não são erro.
 - Pedir nova aprovação de texto — o arquivo em `content/drafts/` com marco `approved` já é aprovado.
 - Pular a pausa no envio "agora" — a pausa é obrigatória (anexo manual de imagem).
 - Tentar autenticar — usar a sessão já logada.
 - Não validar que o arquivo está em `content/drafts/` e com marco `approved` — bloquear se não estiver.
- Agendar sem confirmar o valor exibido no seletor — o LinkedIn pode manter data/hora padrão; confirmar antes de clicar em "Agendar".
- Usar o aviso/toast pós-envio ou procurar um caminho "Ver publicações agendadas" como verificação — confira a entrada em "Agendamento realizado (N)" pelo compositor e compare trecho do texto, dia e hora.
 - Pular o Orca quando a sessão estiver disponível — a ordem é `orca_browser → browser_native → agent_desktop → playwright_mcp`.
- Tratar ferramenta do navegador embutido ausente como falha fatal — na v2 ela pode estar ausente/renomeada; registrar `unavailable` e seguir.
- Prosseguir sem comparar a conta LinkedIn visível com `LINKEDIN_EXPECTED_ACCOUNT` — se divergir, faltar ou não puder ser lida, parar antes da mutação.
- Tratar tela de login do Playwright como erro genérico — parar com `auth_required`, pedir login manual na janela do Playwright e não tentar credenciais.
- Reusar no Playwright uma referência obtida pelo CUA ou pelo agent-desktop, ou vice-versa. Após trocar de rota, capturar snapshot e refs novos.
- Usar o script Playwright CDP read-only para mutar. Scripts de diagnóstico não são o Playwright MCP.
- Tratar a confirmação visual como fallback — screenshot/AX (ou image-analyzer) é a primeira evidência.
- Não selecionar novamente o horário depois de trocar a data.
- Reagendar abrindo um compositor novo em vez de usar `... → Alterar agenda`.
- Não registrar o agendamento no arquivo do post — sem o bloco `<!-- agendado: ... -->` não há rastreabilidade.

## Roadmap (fora de escopo)

- Anexo automático de imagem → docs/roadmap.md.
- Múltiplas contas/redes, métricas → depreciado.

## Atualização do painel operacional

Somente depois da confirmação do agendamento/publicação, registro no post, atualização do topic e movimentação do arquivo para `content/published/`, executar `python scripts/generate_conteudo_os.py`. Não regenerar após tentativa sem confirmação ou resultado ambíguo.
