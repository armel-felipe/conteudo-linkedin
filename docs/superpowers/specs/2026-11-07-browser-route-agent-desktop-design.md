# Rota de browser com agent-desktop e autenticação explícita

- Data: 2026-11-07
- Status: implementado

## Objetivo

Corrigir a publicação/agendamento quando o navegador embutido do OpenCode v2 não
expõe ferramentas utilizáveis e quando o Playwright MCP aponta para o CDP do
OpenWork, que não suporta `Target.createTarget`.

## Cadeia

```text
browser_native → agent_desktop → playwright_mcp → stop
```

- `browser_native`: primeira tentativa; ferramenta ausente ou renomeada é
  `unavailable`, não falha de mutação.
- `agent_desktop`: opera o Chrome já aberto pela CLI `agent-desktop`; confirma o
  nome da conta LinkedIn com o autor antes da primeira mutação; usa árvore de
  acessibilidade quando não há screenshot.
- `playwright_mcp`: último recurso de mutação, com perfil Chrome próprio e
  persistente, sem o CDP do OpenWork. Se a página pedir login, para com
  `auth_required` e pede login manual; nunca tenta credenciais.
- `playwright`: script CDP read-only, somente diagnóstico.
- `stop`: encerramento fail-closed.

## Contrato e receipts

- `agent_desktop` entra em `_RECEIPT_ROUTES`, `_RECEIPT_FALLBACKS`,
  `_BROWSER_BRANCHES` e nas ordens aceitas de `route_attempted`.
- Novo modo de visão `accessibility_tree` com motivos
  `screen_recording_denied` ou `no_screenshot_support`.
- O receipt registra `agent_desktop_attempted` e aceita a sequência de eventos
  com `accessibility_evidence` no lugar de `screenshot`.
- `linkedin_scheduling.complete_receipt` aceita rota, fallback, visão e motivos.

## Autenticação

`auth_required` é um estado próprio, não erro genérico nem `ambiguous_mutation`:

- `agent_desktop`: pedir login manual no Chrome aberto e confirmar a conta.
- `playwright_mcp`: pedir login uma vez na janela do Playwright; o perfil persiste.

## Configuração

O MCP Playwright deixa de usar `--cdp-endpoint http://127.0.0.1:9223` e passa a
usar `--browser chrome`, com perfil próprio persistente. A mudança exige
reiniciar o OpenCode e fazer o primeiro login manual.

## Verificação

- Testes Python e Node cobrem a nova ordem, os receipts e `auth_required`.
- A checagem read-only `scripts/linkedin_browser_check.js` tenta
  `browser_native`, `agent_desktop` e `playwright`, reportando o motivo de cada
  rota.
