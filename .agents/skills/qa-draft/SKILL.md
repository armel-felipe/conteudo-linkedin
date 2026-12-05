---
name: qa-draft
description: Use quando um draft de post estiver em content/drafts/ e o autor humano quiser revisar, aprovar, pedir modificação ou descartar. Aprovar é decisão exclusiva do humano; o agendamento/publicação ocorre em invocação explícita do Bloco 3.
---

# QA de Draft — Revisão humana

## Overview

Revisão humana de drafts do pipeline. O autor decide o destino de cada draft em `content/drafts/` e o agente executa a ação correspondente. **Aprovar é decisão exclusiva do humano; o agente nunca marca `approved` sozinho.**

## Quando Usar / Quando NÃO Usar

- Usar: após o Bloco 2 (drafts com status `drafted`) e antes de publicar/agendar (Bloco 3), quando o autor quer revisar um ou mais drafts.
- NÃO usar: para gerar novos drafts (isso é do Bloco 2); para publicar/agendar (isso é do Bloco 3); para editar código.

## Entrada

- Drafts em `content/drafts/` com status `drafted` (o autor informa qual ou quais).
- Draft autoral salvo sem conversão pode receber revisão textual e factual, mas não topic/status inventado nem aprovação. Um draft convertido explicitamente em topic `origin: author_material`, com associação `draft_file` válida e gates aprovados, segue o mesmo QA humano dos demais topics.
- `docs/guia-escrita.md` (regras canônicas de escrita e preenchimento), `memory/writing_style.md`, `memory/opinions.md`, `memory/professional_experience.md` para orientar ajustes.
- O brief correspondente em `research/briefs/` quando precisar conferir fatos/fontes.
- Quando o draft veio de material autoral, aplicar também o contexto e o registro de evidências produzidos por `develop-author-material`; regras editoriais seguem `docs/guia-escrita.md`.

## Fluxo

1. Identificar a origem e o estado de cada arquivo em `content/drafts/` e confirmar com o autor qual(ais) estão sendo revisados. Para topic autoral, localizar o registro por `draft_file`, não inferir o vínculo pelo nome do arquivo. Draft autoral sem topic pode receber revisão textual, mas não ganha status de topic por isso.
2. Apresentar o(s) draft(s) para leitura do autor.
3. Receber a decisão do autor sobre cada draft:
   - **Aprovar** (com data/hora de agendamento).
   - **Pedir modificação** (com instrução específica).
   - **Editar direto** (autor edita e informa ações ao agente).
   - **Descartar**.
4. Aplicar a decisão conforme a decisão de QA abaixo.
5. Antes da resposta final, se uma correção explícita do autor revelar regra reutilizável, execute o gate de opt-in abaixo: mostre a proposta exata, pergunte se autoriza salvá-la e aguarde. A decisão de QA não é consentimento para essa gravação.

## Decisões de QA

### Aprovar (marco editorial)

Aprovar e agendar são etapas distintas: somente um draft com estado reconhecido pelo fluxo e topic correspondente pode receber o marco humano `approved`; o arquivo continua em `content/drafts/` até a confirmação do Bloco 3. Um draft autoral salvo sem conversão pode ser revisado, mas não aprovado ou agendado. Um topic autoral elegível deve estar em `drafted`, ter `origin: author_material`, apontar para o draft por `draft_file` e ter gates de novidade/diversidade aprovados.

- **Antes de agendar, verificar conflitos** rodando `python scheduling_registry.py --check`. Isso lê os markers `<!-- agendado: ... -->` de todos os posts e detecta:
  - **Conflito de horário**: dois posts no mesmo horário (ex.: tentar agendar para 10/09 10:00 quando outro post já ocupa esse horário).
  - **Conflito de conteúdo**: o mesmo texto agendado duas vezes.
  - Se houver conflito, **não agendar**; propor ao autor outro horário ou outro post.
- Após a decisão explícita do autor, marcar o topic correspondente como `approved` em `research/topics/topics_*.yaml` e adicionar `<!-- approved -->` ao draft atual. Para topics autorais, localizar o topic pelo vínculo `draft_file`. A aprovação vale para o conteúdo exato lido pelo autor; qualquer edição posterior remove o marco e exige novo QA.
- A instrução explícita do autor para agendar esta versão final conta como decisão humana de aprovação desta versão; conversão ou salvamento, sem aprovação/agendamento explícito, não contam.
- Não adicione `<!-- agendado: ... -->` no QA; esse marker só é registrado no Bloco 3 após confirmação do LinkedIn.
- Invocar explicitamente o Bloco 3 (`publicar-linkedin`) quando houver data/hora de agendamento.
- Após a confirmação do agendamento, **mover literalmente** o arquivo de `content/drafts/` para `content/published/` (git mv / mv), registrando o marker `<!-- agendado: ... -->`.
- Não é necessário aguardar a publicação real; basta o agendamento ter sido feito corretamente.

### Pedir modificação

- Registrar a instrução do autor (ex.: "passar li-human-pt no parágrafo 3", "ajustar limite de caracteres", "deixar mais direto na abertura").
- O agente ajusta o draft conforme a instrução; se o autor pedir, rodar `li-human-pt` e revalidar contexto, coesão, narrativa, teto de 3.000 caracteres de texto, bloco interno de fontes e as 3–5 hashtags. Se o draft tinha marco `approved`, removê-lo e retornar o topic a `drafted` antes de reapresentar.
- O draft permanece `drafted`; re-apresentar ao autor para nova decisão.
- Preservar títulos, ordem e tese por padrão, conforme `docs/guia-escrita.md`. Após qualquer alteração factual, revalidar afirmações e fontes; repetir as etapas de revisão e `li-human-pt` aplicáveis ao draft. Não marcar `approved` durante a correção.

### Editar direto (autor)

- O autor edita o arquivo em `content/drafts/` e informa ações ao agente (ex.: "rodar li-human-pt", "ajustar limite de caracteres", "conferir fontes").
- O agente executa as ações pedidas e revalida o draft.
- O draft permanece `drafted` até o autor aprovar.

### Descartar

- Mover literalmente o arquivo de onde estiver para `content/arquived/` (git mv / mv).
- Se houver topic correspondente, marcar como `archived` em `research/topics/topics_*.yaml` e rodar `python scripts/sync_backlog.py --write` para pruná-lo do backlog (o gate `--check` é fail-closed). Para material autoral sem topic, não criar topic nem alterar backlog.
- O material sai do fluxo de aprovação e não é mais considerado.

## Registro opcional de aprendizado (opt-in)

Uma correção explícita pode revelar uma regra editorial reutilizável. Se isso ocorrer, ofereça registro somente após concluir o QA. Se os quatro campos puderem ser preenchidos com segurança e a decisão editorial estiver concluída, a próxima resposta deve ser a proposta de aprendizado no formato abaixo. A resposta só está completa quando inclui os quatro campos e termina com a pergunta exata do template; não encerre apenas dizendo que não salvou, não resuma a regra em prosa e não peça informações já disponíveis:

```text
Proposta de aprendizado (não salva)
- recorded_on: YYYY-MM-DD
- mode: topic_batch
- categories: [<códigos permitidos>]
- general_rule: <regra generalizada de até 180 caracteres>

Você autoriza salvar exatamente este preview para aprendizado futuro?
```

Use `mode: topic_batch`; `categories` aceita somente estes códigos: `missing_context`, `weak_source`, `overcompression`, `structure_drift`, `voice_generic`, `causal_gap`, `unsupported_inference`, `repetition`, `other`. O preview não inclui draft/trechos, diffs, citações, URLs, nomes de pessoas nem desempenho. Aprovação, edição, descarte ou frases como “use seu julgamento” não autorizam essa persistência. A pergunta do template é a solicitação de consentimento; pare e aguarde a resposta. Se o preview mudar, mostre um novo preview completo e confirme novamente. Sem “sim” inequívoco, não salve nem insista.

Formato é literal: copie o bloco acima e substitua somente os valores. Não traduza os nomes dos campos, não mude a pergunta final e não acrescente prosa antes ou depois do bloco.

Com consentimento, envie somente o JSON aprovado por stdin para `python scripts/record_editorial_feedback.py --confirm-opt-in`. Use o CLI em vez de editar a auditoria manualmente e confirme o resultado. Recusa ou falha significa nenhum registro; mantenha o aprendizado apenas nesta conversa.

## Regras

- `approved` só é carimbado pelo humano; o arquivo pode permanecer aprovado em `content/drafts/` até o Bloco 3.
- O Bloco 3 move o arquivo de `content/drafts/` para `content/published/` somente após a confirmação no LinkedIn.
- Descartar move para `content/arquived/` (decisão exclusiva do autor).
- Draft autoral salvo a pedido pode ser revisado, mas ausência de topic/estado reconhecido impede carimbar `approved` e impede a entrada no Bloco 3; não criar topic ou status de topic durante o QA.
- Não publicar nem agendar dentro do QA; após a aprovação, o Bloco 3 é invocado explicitamente.
- Revalidar conforme `docs/guia-escrita.md` (tamanho, esqueleto, completude narrativa, bloco interno de fontes e hashtags) após qualquer ajuste.

## Atualização do painel operacional

Depois de persistir uma edição do draft ou uma transição de topic para `approved`/`archived`, executar `python scripts/generate_conteudo_os.py` para atualizar a visão e remover estados fora do escopo. No descarte, primeiro conclua a movimentação, atualização de status e sincronização obrigatória do backlog. Não gerar após consulta sem alteração persistida.
