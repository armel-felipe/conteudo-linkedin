# Contrato de Rota de Navegador

Este documento define a rota normativa para qualquer skill ou script que opere
um navegador no pipeline editorial. A cadeia de browser é sempre:

```text
orca_browser → browser_native → agent_desktop → playwright_mcp → stop
```

O **modo de visão** é uma dimensão ortogonal à cadeia de browser: `native` (o
modelo lê o screenshot direto), `image-analyzer` (leitura delegada quando não há
visão nativa ou ela falha) ou `accessibility_tree` (leitura pela árvore de
acessibilidade quando o host não oferece screenshot). O `image-analyzer` lê o
screenshot de **qualquer** rota de browser que tenha funcionado; ele não é um
passo da cadeia.

Os nomes normativos das rotas de browser são:

### Gate da conta LinkedIn

Antes da primeira mutação em qualquer rota, leia somente `LINKEDIN_EXPECTED_ACCOUNT`
do `.env`; não use `source .env` nem mostre o arquivo. Compare por igualdade exata o
nome da conta visível com o valor configurado, removendo apenas rótulos de interface
como “Eu”. Se corresponder, prossiga sem pedir confirmação ao autor. Se divergir, a
variável estiver ausente/vazia ou a conta não puder ser identificada, pare antes da
mutação e peça intervenção humana. Nunca tente outra conta ou perfil para contornar
a divergência.

- `orca_browser`: primeira tentativa, usando `ORCA tab`/`ORCA goto`/`ORCA
  snapshot`/`ORCA click` do Orca CLI, na aba do worktree ativo. Verifica o estado
  da sessão; aplica o gate da conta LinkedIn acima antes da primeira mutação.
  Login ausente exige parar para login manual nessa mesma sessão.
- `browser_native`: segunda tentativa, navegador embutido exposto pelo harness do agente, distinto
  da aba do Orca (CUA embedded browser). Quando disponível, deve abrir ou selecionar a aba, capturar
  screenshot e usar visão nativa para localizar, ler e confirmar elementos antes
  de qualquer mutação; também resume conteúdo, data, hora, botões, menus e prévia.
- `agent_desktop`: rota de mutação no desktop, executada pela CLI
  `agent-desktop` sobre o Chrome já aberto e autenticado. Lê a árvore de
  acessibilidade, aplica o gate da conta antes da primeira mutação e nunca lê
  senha, cookie ou token.
- `playwright_mcp`: último recurso de mutação. Usa o Playwright MCP com perfil
  Chrome próprio e persistente, distinto do CDP do OpenWork, que não suporta
  criação de aba. Aplica o gate da conta antes da primeira mutação. Na primeira
  execução, se o perfil não estiver autenticado, a rota para com `auth_required` e
  instrui o login manual; não tenta credenciais.
- `playwright`: script read-only via CDP (`scripts/linkedin_browser_check.js`),
  somente diagnóstico. Nunca é rota de mutação.
- `stop`: encerramento fail-closed quando nenhuma rota conclui a operação.

Os modos de visão normativos são:

- `native`: o modelo lê o screenshot direto.
- `image-analyzer`: leitura delegada, usada quando o modelo não tem visão nativa
  (`no_native_vision`) ou quando a visão nativa falha (`native_failed`). Recebe o
  screenshot e retorna a leitura da tela.
- `accessibility_tree`: leitura pela árvore de acessibilidade quando o host não
  fornece screenshot (por exemplo, permissão de gravação de tela negada). Usa
  `screen_recording_denied` ou `no_screenshot_support` como motivo e não substitui
  a verificação de estado após a mutação.

Termos de resultado:

- `ambiguous_mutation`: resultado em que uma operação de mutação pode ter sido
  aplicada, mas seu resultado não foi confirmado.
- `fail_closed` (também referido como **fail-closed**): comportamento
  obrigatório diante de uma mutação ambígua: interromper novas ações e não
  presumir sucesso.
- `auth_required`: a rota abriu o LinkedIn em tela de login ou `authwall`. Não é
  falha genérica: interromper, informar qual janela precisa de login manual e
  nunca tentar credenciais.

## Ordem e limite do fallback

1. Registrar a intenção e verificar primeiro se o Orca CLI, a sessão e a aba do
   worktree estão disponíveis. Se estiverem, abrir/selecionar a aba e capturar
   screenshot. Indisponibilidade é `unavailable`, não falha de mutação.
2. Se Orca estiver indisponível ou falhar **antes do envio**
   (`dispatched: false` e `mayHaveChangedState: false`), tentar `browser_native`;
   se essa rota também estiver indisponível ou falhar antes do envio, usar
   `agent_desktop` sobre o Chrome aberto. Aplicar o gate da conta LinkedIn acima
   antes de mutar; ler a tela pela árvore de acessibilidade quando não houver screenshot.
3. Se `agent_desktop` estiver indisponível ou falhar antes do envio, tentar
   `playwright_mcp` com o perfil próprio. Se a identidade da conta estiver errada
   ou não puder ser identificada conforme o gate, parar; não tentar outra conta
   ou perfil. Se a
   página abrir em
   login/`authwall`, parar com `auth_required` e pedir login manual na janela do
   Playwright; nunca tentar credenciais.
4. Se uma ação puder ter sido enviada ou o resultado continuar incerto, não
   repetir a mutação por outra rota. Registrar `ambiguous_mutation` e parar em
   `fail_closed`.
5. O script `playwright` via CDP permanece read-only e serve apenas a diagnóstico;
   não o confundir com Playwright MCP nem usá-lo para mutação.
6. Um `auth_required` no Orca pede login manual na própria sessão Orca; não
   trocar de perfil como fallback para contornar a autenticação.
7. Se nenhuma rota de mutação segura estiver disponível, registrar a rota efetiva
   e parar. Não abrir outro composer nem inferir sucesso.

Fallback mutável exige evidência de que a tentativa anterior não foi enviada e
não alterou estado. Em especial, timeout, desconexão ou erro após o envio de uma
ação deve ser tratado como `ambiguous_mutation`, não como autorização para repetir.

Toda operação deve registrar, no artefato ou log persistente, pelo menos a rota
efetiva (`orca_browser`, `browser_native`, `agent_desktop`, `playwright_mcp`, `playwright` ou
`stop`), o modo de visão (`native`, `image-analyzer` ou `accessibility_tree`), o
tipo de operação, o motivo, o resultado e, quando houver, a verificação do estado
após a mutação. A ausência de registro torna a
operação não auditável e impede sua aprovação.

## Leitura e inspeção

Para abrir, ler, localizar elementos, capturar estado ou inspecionar uma tela:

- usar `orca_browser` primeiro, tratando CLI/sessão/aba ausente como
  `unavailable` e seguindo para a próxima rota;
- usar `browser_native` em seguida; depois `agent_desktop` quando as rotas
  embutidas não estiverem disponíveis ou falharem antes do envio;
- usar `playwright_mcp` com perfil próprio quando o Chrome externo não puder ser
  usado, parando em `auth_required` se o perfil não estiver autenticado;
- permitir `playwright` somente como diagnóstico read-only, depois da tentativa visual;
- delegar ao `image-analyzer` se o modelo não tiver visão nativa ou ela falhar;
- registrar a rota efetiva mesmo quando a operação terminar sem dados;
- em caso de falha em todas as rotas, parar sem converter uma leitura incerta em
  uma decisão editorial.

Leituras não devem criar, enviar ou alterar conteúdo. Uma ação de inspeção que
possa alterar estado deve ser classificada como mutação antes de ser executada.

## Publicar, agendar, reagendar e excluir

Publicar, agendar, reagendar e excluir são mutações de alto risco. Para cada
uma delas:

- confirmar o alvo, o conteúdo e a intenção antes do envio;
- usar `orca_browser` como primeira tentativa, depois `browser_native` e
  `agent_desktop` quando cada rota anterior estiver indisponível ou falhar antes
  do envio;
- aplicar o gate da conta LinkedIn antes da primeira mutação em qualquer rota:
  conta correspondente a `LINKEDIN_EXPECTED_ACCOUNT` prossegue sem confirmação;
  divergência, variável ausente/vazia ou identidade ilegível exige parar sem
  trocar de conta/perfil;
- usar `playwright_mcp` com perfil próprio como último recurso, parando em
  `auth_required` quando o login manual for necessário;
- usar `image-analyzer` quando não houver visão nativa ou ela falhar; usar
  `accessibility_tree` quando o host não fornecer screenshot;
- usar `playwright` somente como diagnóstico read-only, nunca como rota de mutação;
- após o envio, verificar o estado no navegador ou por uma leitura independente
  antes de registrar sucesso;
- se o estado não puder distinguir sucesso de não execução, classificar como
  `ambiguous_mutation` e aplicar `fail_closed`;
- em `fail_closed`, não repetir, não publicar novamente, não reagendar, não
  excluir, não criar uma duplicata e não avançar o item para o próximo estado do
  pipeline.

Em particular, diante de um resultado ambíguo, **nunca abrir novo composer**:
o composer existente pode conter uma mutação já enviada ou um rascunho cujo
estado ainda precisa ser verificado. A próxima ação permitida é somente a
verificação de estado e, se necessário, a intervenção humana definida pelo
pipeline.

## Registro mínimo

Cada execução deve preservar:

- operação solicitada e alvo identificado;
- rota tentada e rota efetiva;
- modo de visão e, quando houver, a razão do fallback de visão
  (`no_native_vision`, `native_failed`, `screen_recording_denied` ou
  `no_screenshot_support`) e a razão do fallback de rota (por exemplo, ferramenta
  do navegador embutido indisponível ou CUA falhou sem despacho);
- ponto em que a mutação foi ou não confirmada;
- evidência da verificação de estado;
- classificação final (`success`, `failed`, `ambiguous_mutation` ou `stop`);
- qualquer aplicação de `fail_closed`.

`scheduled_list_confirmed` deve estar confirmado antes de registrar o
`timestamp_registered` e o `timestamp`, e ambos devem ser validados antes da
persistência local. Somente evidência `real_existing_post` pode liberar esse
registro; `real_non_destructive`, `simulated` e `not_run` são sempre dry-run ou
observação sem mutação e devem ser rejeitados pelo gate.

Skills e scripts que não conseguirem produzir esse registro devem parar antes
de executar uma mutação.

## Logs de execução JSONL

O logger compartilhado persiste um evento JSON por linha em `runs/`. O envelope
mínimo contém `run_id`, `timestamp`, `stage`, `event`, `route_attempted`,
`effective_route`, `state`, `duration_ms`, `receipt_ref` e `reason` quando
aplicáveis. O ciclo normal é `started` seguido por `completed`, `blocked` ou
`fallback`.

O logger é somente observabilidade: não controla o navegador e não executa
publicação, agendamento ou exclusão. Antes de serializar, ele sanitiza
recursivamente valores associados a `AUTH_TOKEN`, `CT0`, cookies, API keys,
authorization headers, senhas, identificadores de conta e conteúdo privado.
`runs/` é diretório local e não deve ser incluído em commits; somente fixtures
sanitizadas e testes são versionáveis.
