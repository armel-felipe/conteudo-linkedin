# Prioridade do navegador do Orca — Design

## Intenção

Em tarefas web deste projeto, priorizar o navegador embutido do Orca por seu
contexto isolado por worktree e deixar explícitos os fallbacks para evitar usar
Chrome externo sem antes verificar essa opção.

## Abordagem escolhida

Registrar a política no `AGENTS.md`, no contrato compartilhado de rotas e na
skill `publicar-linkedin`; estender os receipts/validadores e testes para que a
rota `orca_browser` e sua ordem sejam auditáveis. Uma regra somente na skill
seria fácil de contornar; uma configuração global alteraria outros projetos e
não foi autorizada.

## Ordem proposta

```text
orca_browser → browser_native → agent_desktop → playwright_mcp → stop
```

- `orca_browser`: navegador embutido do Orca, selecionado pelo CLI da sessão e
  limitado à aba/worktree da tarefa. Confirmar com o autor o nome da conta LinkedIn
  visível antes da primeira mutação; divergência ou identidade não confirmável exige
  parar, sem trocar de conta/perfil.
- `browser_native`: navegador embutido exposto diretamente pelo harness.
- `agent_desktop`: Chrome aberto, conforme as regras atuais de confirmação de
  conta e observação.
- `playwright_mcp`: último recurso mutável, com perfil próprio persistente.
- `playwright`: somente diagnóstico read-only, fora da cadeia de mutação.

Avançar para o próximo fallback somente se a rota anterior estiver indisponível
ou tiver falhado comprovadamente antes de qualquer envio/mutação. Login ausente
no Orca requer parar e pedir login manual nessa sessão; mutação ambígua exige
`fail_closed` e nunca autoriza repetir em outra rota. As regras de confirmação
de conta, slot, preview, verificação pós-agendamento, registro, movimentação,
sincronização do backlog e encerramento de abas permanecem inalteradas.

## Escopo e não objetivos

- Escopo: instruções deste repositório, contrato de rotas, receipts e testes de
  agendamento/publicação.
- Não objetivos: alterar configurações globais do Orca, instalar extensões,
  migrar sessões/login, mudar o comportamento de navegação de outros projetos
  ou remover qualquer fallback existente.

## Validação

Testar a ordem permitida e rejeitar históricos fora de ordem; validar receipts
da rota Orca, fallback para a rota integrada, regras de ambiguidade e preservar
compatibilidade com receipts históricos. Executar os testes de contrato e os
gates do fluxo de agendamento.
