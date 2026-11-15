# Editorial Batch Runner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar um runner testável para o Bloco 2, integrar a skill do OpenCode a ele e recuperar `topic_20261109_01` em um novo run sem refazer pesquisa.

**Architecture:** A máquina de estados Python reutiliza as APIs canônicas de `editorial_batch.py` e recebe callbacks explícitos para execução e revisão isoladas; ela valida gates, escolhe o próximo stage e persiste checkpoints. A skill `run-editorial-batch` usa a CLI do runner para preparar/consultar/registrar stages, despacha tarefas do OpenCode e passa resultados estruturados em JSON; a recuperação usa um run novo e mantém o run inválido intacto.

**Tech Stack:** Python 3.12+, PyYAML, pytest, OpenCode skills e tarefas isoladas do runtime.

## Global Constraints

- Manter a fila congelada e processar um topic por vez.
- Executar exatamente `research-topic` → `brief_review_gauntlet` → `write-post` → `critique-post` → `correction_gauntlet` → `humanize_pass_1` → `humanize_review_1` → `humanize_pass_2` → `humanize_review_2`.
- Reviews scoped mantêm os gates já definidos; o runner não afrouxa coverage, hard failures nem critérios factuais/editoriais.
- Persistir cada etapa pela ordem canônica: artefato → resultado → estado → evento → manifesto.
- Retomada só pula checkpoints completos, canônicos e válidos; divergência preserva arquivos e falha fechado.
- Executores e revisores de produção são tarefas novas e isoladas; testes usam callbacks determinísticos simulados.
- Erro de um topic bloqueia só aquele topic e a fila pode prosseguir; corrupção de estado terminal nunca é reclassificada.
- O estado final é `drafted`; não marcar `approved`, agendar ou publicar.
- Preservar `runs/run_20261109_001/` sem alteração e não repetir a pesquisa na recuperação.

---

## Arquivos e responsabilidades

- Criar `editorial_batch_runner.py`: controlador da máquina de estados, interfaces de callback, validação de ordem/retomada e coordenação com `editorial_batch.py`.
- Criar `tests/test_editorial_batch_runner.py`: testes unitários e de integração com callbacks simulados para o runner.
- Modificar `tests/test_batch_skill.py`: apenas se testes de regressão precisarem validar integração com os helpers canônicos existentes; manter testes unitários existentes.
- Modificar `.agents/skills/run-editorial-batch/SKILL.md`: procedimento de runtime que chama o runner para inicializar/retomar, despacha tarefas isoladas e entrega resultados estruturados sem montar YAML manualmente.
- Modificar `AGENTS.md` ou `README.md` apenas se for necessário documentar a interface executável e o processo de recuperação; manter um único contrato canônico.
- Criar `scripts/recover_editorial_run.py` somente se a recuperação exigir uma operação específica reutilizável; caso contrário, usar a interface pública do runner diretamente e não criar script descartável.
- Criar teste da recuperação em `tests/test_editorial_batch_runner.py`, usando diretório temporário e fixtures, sem acessar ou alterar o run real.

## Interfaces a implementar

No novo módulo, definir:

```python
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class StageArtifact:
    artifact_path: str
    artifact_content: str
    result: dict[str, Any]
    review: dict[str, Any]

StageCallback = Callable[[str, str, dict[str, Any]], StageArtifact]

def prepare_batch(workspace_root, runs_dir, backlog_path, topics_dir,
                  selection, run_id) -> dict[str, Any]: ...

def next_action(workspace_root, runs_dir, run_id) -> dict[str, Any]: ...

def commit_stage(workspace_root, runs_dir, run_id, topic_id, stage,
                 cycle, output: StageArtifact) -> dict[str, Any]: ...

def update_topic_status(topics_dir, topic_id, expected_status,
                        new_status) -> None: ...

def run_batch(workspace_root, runs_dir, backlog_path, topics_dir,
              selection, run_id, callback: StageCallback) -> dict[str, Any]: ...
```

`StageCallback` recebe `(topic_id, stage, context)` e devolve uma saída estruturada com artefato e review do mesmo caminho relativo. O runner não importa nem chama ferramentas OpenCode; a skill é o adaptador de callback em produção. `run_batch` valida a ordem dos stages, usa `resume_stage`/`checkpoint_valid`, executa até o lote chegar a estado terminal e delega toda escrita de run a `freeze_manifest`, `persist_stage` e `continue_after_failure`. Uma função separada atualiza atomicamente o status do topic: `ready_for_research` → `researched` somente após `brief_review_gauntlet`, e `researched` → `drafted` somente após `humanize_review_2`. A escolha do ciclo e a forma como feedback de retry chega ao callback devem reutilizar `run_gauntlet` quando compatível com os checkpoints; antes de implementar, verificar e documentar no código como o resultado dos ciclos aprovados é convertido em um único commit idempotente por stage.

Como o skill runtime não pode importar funções Python diretamente, o módulo também expõe CLI `python3 -m editorial_batch_runner` com subcomandos `prepare`, `next`, `commit` e `block`. A CLI consome/emite JSON estruturado, usa as mesmas APIs públicas e nunca aceita YAML de estado arbitrário. `run_batch` com callbacks é a interface de integração testável.

### Task 1: Reproduzir e especificar a fronteira do runner

**Files:**
- Create: `tests/test_editorial_batch_runner.py`
- Read/consume: `editorial_batch.py`, `gauntlet_loop.py`

**Interfaces:**
- Consumes: `CANONICAL_STAGES`, `load_and_select_topics`, `freeze_manifest`, `persist_stage`, `continue_after_failure`, `resume_stage`, `checkpoint_valid`, `validate_review`.
- Produces: regressões vermelhas que mostram interface CLI ausente, recusa de manifesto manual incompatível e ordem de stages exigida.

- [ ] **Step 1: Escrever teste de ordem e contrato do callback**

Adicionar um teste que importe `run_batch` e execute com callback falso que registra cada `(topic_id, stage)`. Esperar a sequência integral de `CANONICAL_STAGES` e o resultado terminal `completed`. Adicionar teste do subcomando `prepare`, usando `subprocess.run`, que espera exit 0 e JSON com run id e fila.

```python
def test_run_batch_executes_one_topic_in_canonical_order(tmp_path):
    fixture_one_ready_topic(tmp_path)
    seen = []

    def callback(topic_id, stage, context):
        seen.append((topic_id, stage))
        return approved_stage_artifact(tmp_path, topic_id, stage)

    result = run_batch(
        tmp_path, tmp_path / "runs", tmp_path / "content/backlog.md",
        tmp_path / "research/topics", "1", "run_001", callback,
    )

    assert [stage for _, stage in seen] == CANONICAL_STAGES
    assert result["status"] == "completed"
```

- [ ] **Step 2: Executar o teste e confirmar falha por interface ausente**

Run: `python3 -m pytest tests/test_editorial_batch_runner.py -q`
Expected: FAIL porque `editorial_batch_runner.py` e sua CLI ainda não existem.

- [ ] **Step 3: Adicionar fixtures mínimas determinísticas**

Criar helpers locais ao teste para um topic válido com score, novidade, backlog, artefato curto para stages não editoriais e review validável. Não reutilizar caminhos ou artefatos do workspace real.

- [ ] **Step 4: Rodar testes de contratos atuais**

Run: `python3 -m pytest tests/test_batch_skill.py -q`
Expected: `82 passed` antes da implementação do runner.

### Task 2: Implementar API pública do controlador e execução sequencial

**Files:**
- Create: `editorial_batch_runner.py`
- Modify: `tests/test_editorial_batch_runner.py`

**Interfaces:**
- Consumes: interfaces declaradas na seção “Interfaces a implementar”.
- Produces: `StageArtifact`, `prepare_batch`, `next_action`, `commit_stage`, `run_batch` e CLI `python3 -m editorial_batch_runner`.

- [ ] **Step 1: Definir `StageArtifact` e tipos de callback**

Implementar dataclass imutável e validar que `result.artifact == artifact_path`, que os campos são do tipo esperado e que o caminho é relativo/canônico.

- [ ] **Step 2: Testar preparação e congelamento idempotentes**

Testar `prepare_batch` com fixture, garantir seleção somente pronta e gateada, fila ordenada/canonizada, manifesto criado via `freeze_manifest` e repetição da mesma chamada sem alterar fila.

- [ ] **Step 3: Implementar `prepare_batch` com helpers existentes**

Chamar `load_and_select_topics` e `freeze_manifest`; não recalcular fingerprint nem escrever YAML diretamente. Validar que a seleção não resulta em fila vazia.

- [ ] **Step 4: Testar descoberta do próximo stage e integridade**

Testar estado inicial, checkpoint válido após um stage, estado final `already_complete`, checkpoint ausente e checkpoint divergente. Divergência deve resultar em erro fail-closed antes de callback.

- [ ] **Step 5: Implementar `next_action`**

Carregar manifesto/estado por APIs canônicas, validar eventuais checkpoints, chamar `resume_stage`, e retornar apenas a próxima ação estruturada (`run_id`, `topic_id`, `stage`, `cycle`, `artifact_path` se já conhecido, `feedback`). Não permitir saltos nem editar manifesto congelado.

- [ ] **Step 6: Implementar CLI pública em JSON**

Implementar `python3 -m editorial_batch_runner prepare --selection <valor> --run-id <id>`, `next --run-id <id>`, `commit --run-id <id> --topic-id <id> --stage <stage> --cycle <n> --input <json-file>` e `block --run-id <id> --topic-id <id> --input <json-file>`. `prepare`, `next`, `commit` e `block` retornam um objeto JSON em stdout; erros estruturados vão para stderr com exit code não zero. `commit` lê JSON contendo `artifact_path`, `artifact_content`, `result` e `review`; não aceita caminho absoluto nem YAML fornecido pelo chamador. Testar cada subcomando com `subprocess.run` em diretório temporário.

- [ ] **Step 7: Testar persistência por `commit_stage`**

Verificar que somente o stage indicado por `next_action` pode ser persistido; caminho, result e review divergentes são rejeitados; um segundo commit idêntico é idempotente.

- [ ] **Step 8: Implementar `commit_stage`**

Validar output e chamar `persist_stage` sem criar caminhos laterais. Atualizar apenas campos já geridos por `persist_stage`; não duplicar regras de estado.

- [ ] **Step 9: Implementar `run_batch` usando callbacks isolados**

  Percorrer queue sequencialmente. Para cada stage, carregar contexto isolado, invocar callback, validar review com `validate_review`, e persistir via `commit_stage`. Em erro/review bloqueante, chamar `continue_after_failure`, guardar motivo e respeitar a política de continuar para próximo topic. Se todos os stages já estiverem completos, retornar `batch_terminal_result` sem callback nem escrita. Transições de status ficam para Task 4.

- [ ] **Step 10: Executar testes do runner e regressões do lote**

Run: `python3 -m pytest tests/test_editorial_batch_runner.py tests/test_batch_skill.py -q`
Expected: PASS para todos os testes.

### Task 3: Integrar ciclos Gauntlet e retomada fail-closed

**Files:**
- Modify: `editorial_batch_runner.py`
- Modify: `tests/test_editorial_batch_runner.py`

**Interfaces:**
- Consumes: `StageArtifact`, callbacks e `run_gauntlet`/`validate_review`.
- Produces: ciclo de até cinco tentativas, feedback ligado a critérios, commit único do ciclo aprovado e retomada idempotente.

- [ ] **Step 1: Testar retry de qualidade com callback**

Callback de fixture retorna uma review `feedback` com `required_fix` no primeiro ciclo e uma review aprovada no segundo. Asserir que o feedback completo aparece no contexto da segunda tentativa e que só o resultado terminal aprovado avança o stage.

- [ ] **Step 2: Testar hard failure, schema inválido e máximo de ciclos**

Cobrir `hard_failures`, JSON/objeto inválido, `coverage < 0.99` sem gap acionável e cinco ciclos sem aprovação. Asserir status `blocked`, persistência do erro e nenhuma invocação para stage posterior.

- [ ] **Step 3: Integrar o procedimento Gauntlet sem duplicar persistência**

Usar `run_gauntlet` para executar tentativas isoladas e coletar seu resultado; persistir no lote somente pelo contrato canônico do `editorial_batch.py`. Caso a interface atual do Gauntlet conflite com checkpoint por stage, adaptar o runner com um adaptador pequeno e teste explícito; não criar segundo formato de review.

- [ ] **Step 4: Testar retomada depois de interrupção**

Interromper callback após um commit válido, chamar `run_batch` novamente com mesma seleção/run id e garantir que o stage já comprometido não seja chamado novamente. Injetar estado/evento com divergência e garantir que nada seja sobrescrito.

- [ ] **Step 5: Executar regressões específicas**

Run: `python3 -m pytest tests/test_editorial_batch_runner.py tests/test_batch_skill.py tests/test_editorial_gates.py -q`
Expected: PASS.

### Task 4: Persistir transições de status do topic

**Files:**
- Modify: `editorial_batch_runner.py`
- Modify: `tests/test_editorial_batch_runner.py`
- Read/consume: `research/topics/topics_*.yaml`

**Interfaces:**
- Consumes: topic id, status esperado, status novo e diretório de topics.
- Produces: `update_topic_status(topics_dir, topic_id, expected_status, new_status) -> None`, com gravação atômica e validação de transição.

- [ ] **Step 1: Escrever testes de transição e idempotência**

Cobrir `ready_for_research` → `researched`, `researched` → `drafted`, tentativa de transição fora de ordem, topic inexistente, status inesperado e repetição segura do mesmo status final. Asserir que nenhum caminho marca `approved`.

- [ ] **Step 2: Implementar atualização atômica do YAML de topics**

Localizar o único topic id nos arquivos `topics_*.yaml`, validar o status esperado, gravar por arquivo temporário no mesmo diretório e `os.replace`; rejeitar duplicidade de id ou alteração de status inesperada.

- [ ] **Step 3: Integrar status às fronteiras de stage**

Atualizar `researched` somente depois do commit válido de `brief_review_gauntlet`; atualizar `drafted` somente depois do commit válido de `humanize_review_2`. Na retomada, reconciliar apenas transições que correspondam a checkpoint canônico já aprovado; caso contrário, falhar fechado.

- [ ] **Step 4: Rodar testes focados de status e runner**

Run: `python3 -m pytest tests/test_editorial_batch_runner.py -q`
Expected: PASS.

### Task 5: Adaptar skill para o runner, sem montagem manual de estado

**Files:**
- Modify: `gauntlet_loop.py` only to expose/refactor a shared one-cycle journal/evaluation API used by both Gauntlet and CLI.
- Modify: `editorial_batch_runner.py` to expose CLI `attempt` that persists one isolated executor/reviewer result, returns actionable retry feedback or commits only terminal approval.
- Modify: `tests/test_editorial_batch_runner.py` and `tests/test_gauntlet_loop.py` for one-cycle persistence and replay.
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Modify: `tests/test_batch_skill.py`

**Interfaces:**
- Consumes: runner CLI `prepare`, `next`, `attempt`, `commit` (approved-terminal recovery only) e `block`; formatos estruturados de `StageArtifact`; shared one-cycle journal/evaluation API em `gauntlet_loop.py`.
- Produces: instruções de produção que despacham executores/revisores OpenCode isolados e passam os outputs ao runner.

- [ ] **Step 1: Testar registro de uma tentativa via CLI**

Adicionar teste que prepara um run em fixture, faz o primeiro stage output/review chegar pelo JSON de `attempt`, e verifica journal Gauntlet nativo com evento/review persistidos. Uma review com `required_fix` deve retornar `retry`, manter o stage como pendente e expor feedback completo; uma review aprovada só comita o stage quando for o resultado terminal. Cobrir ciclo 5 sem aprovação como `blocked`, retomada após restart com ciclo/feedback preservados, schema inválido e journal divergente sem mutação.

- [ ] **Step 2: Implementar API de tentativa compartilhada com `run_gauntlet`**

Adicionar em `gauntlet_loop.py` uma API pública para registrar/avaliar um ciclo de executor/revisor sem terminalizar o Gauntlet prematuramente. Refatorar `run_gauntlet` para compartilhar validação, classificação retry/approved/blocked e formato de journaling com essa API; manter os arquivos `cycle-NN.yaml`, `events.yaml`, `state.yaml` e semântica existentes. `attempt` CLI usa essa API, registra no journal `runs/<run>/topics/<topic>/gauntlet/<stage>/`, e só chama `commit_stage` após approval terminal; tentativas intermediárias nunca avançam etapa.

- [ ] **Step 3: Rodar testes de runner/Gauntlet**

Run: `python3 -m pytest tests/test_editorial_batch_runner.py tests/test_gauntlet_loop.py -q`
Expected: PASS.

- [ ] **Step 4: Adicionar testes de contrato da skill**

Asserir que a skill declara o runner como única interface de estado, proíbe criação manual de manifest/state/events, exige despacho isolado e lista os comandos/chamadas públicos usados.

- [ ] **Step 5: Atualizar sequência procedural**

Documentar: CLI `prepare`/retomada → `next` → despachar executor e revisor em tarefas novas → salvar resultado JSON transitório → `attempt` → repetir com o feedback retornado até terminal approval ou blocking. Não usar `commit` para reviews intermediárias. Definir comportamento para output inválido, review feedback, bloqueio e fila vazia. Arquivos JSON transitórios ficam em diretório temporário aprovado e são removidos após persistência; não copiar prompts ou respostas externas a mais lugares do que o contrato de reviews exige.

- [ ] **Step 6: Rodar testes da skill, runner e Gauntlet**

Run: `python3 -m pytest tests/test_batch_skill.py tests/test_editorial_batch_runner.py tests/test_gauntlet_loop.py -q`
Expected: PASS.

### Task 6: Recuperar a rodada em novo run sem pesquisa

**Files:**
- Modify: `editorial_batch_runner.py` somente se faltar API pública de recuperação com origem rastreável.
- Create (condicional): `scripts/recover_editorial_run.py` se recuperação precisar de CLI reutilizável.
- Create: artefatos em `runs/run_20261109_002/` se ainda não existir na hora da execução (runtime local conforme `.gitignore`); se existir, escolher um novo id livre sem alterar qualquer run existente.
- Modify: `research/topics/topics_2026-11-09.yaml` somente depois de gates aprovados, no momento exato exigido pelo contrato.
- Modify: `content/drafts/topic_20261109_01.md` somente após write-post e todos os gates aprovarem.

**Interfaces:**
- Consumes: brief já existente `research/briefs/topic_20261109_01.md`, fila e gates canônicos.
- Produces: novo run que registra `recovered_from: run_20261109_001`, não chama etapa de pesquisa externa novamente e inicia recuperação pelo checkpoint canônico do brief.

- [ ] **Step 1: Testar recuperação com brief existente**

Fixture de run inválido preservado e brief pronto; iniciar run novo com seleção explícita, referenciar origem, verificar que callback de `research-topic` recebe o brief existente e que nenhuma ferramenta de pesquisa é invocada.

- [ ] **Step 2: Implementar metadado de recuperação no novo manifesto**

Adicionar campo opcional documentado `recovered_from` ao manifesto somente no novo run; não alterar contrato `queue_frozen`, queue, scores ou fingerprint. Validar que o run de origem permanece byte-a-byte inalterado.

- [ ] **Step 3: Revalidar o brief por tarefa revisora isolada**

Executar revisão factual fresh contra o brief atual. A saída deve cumprir schema, incluir `review_scope: factual` e evidência literal exigida para artefatos editoriais. Persistir primeiro a etapa canônica `research-topic` usando o artefato já existente; então persistir `brief_review_gauntlet` após aprovação. Não executar Last30Days nem websearch nesta recuperação.

- [ ] **Step 4: Continuar os stages restantes pelo runner**

Executar escrita, crítica, correção e as duas passagens de humanização com seus revisores isolados, gates e checkpoints. Se algum stage bloquear, parar esse topic e reportar o checkpoint; não aprovar ou publicar.

- [ ] **Step 5: Verificar recuperação e integridade dos dados**

Confirmar que o diretório do run original não mudou, o novo run tem queue fingerprint válido e commits canônicos, o brief recuperado tem o mesmo hash do artefato de entrada até eventual correção aprovada, nenhum registro de pesquisa nova foi produzido, e o topic só muda para `drafted` após o stage terminal.

### Task 7: Verificação completa e entrega

**Files:**
- Test: suíte do repositório.
- Inspect: `git diff --check`, run antigo e novo run.

**Interfaces:**
- Consumes: runner, skill e artefatos da recuperação.
- Produces: evidência verificável de testes e estado terminal; sem publicação.

- [ ] **Step 1: Rodar testes focados**

Run: `python3 -m pytest tests/test_editorial_batch_runner.py tests/test_batch_skill.py tests/test_editorial_gates.py -q`
Expected: PASS.

- [ ] **Step 2: Rodar a suíte completa**

Run: `python3 -m pytest tests -q`
Expected: exit code 0, zero failures.

- [ ] **Step 3: Verificar whitespace e estado dos arquivos**

Run: `git diff --check`
Expected: saída vazia e exit code 0. Inspecionar `git status --short` para garantir que alterações anteriores do usuário e artefatos não relacionados não foram staged.

- [ ] **Step 4: Confirmar invariantes do Bloco 2**

Checar no manifesto/estado do novo run: `queue_frozen: true`, fila igual à seleção explícita, todos os eventos válidos, último stage `humanize_review_2` aprovado, estado `completed`, topic `drafted`, nenhum `approved`, nenhum envio LinkedIn e run antigo inalterado.

## Self-review do plano

- O diagnóstico e a falta de runner de produção são tratados nas Tasks 1–2.
- Ordem, callbacks, validação e persistência são tratados nas Tasks 2–3.
- Transições `researched`/`drafted` são tratadas na Task 4, após os checkpoints que liberam cada status.
- Execução em tarefas OpenCode isoladas é integrada na Task 5.
- Recuperação sem pesquisa e run antigo imutável são tratados na Task 6.
- Gates, estado final e ausência de publicação são tratados nas Tasks 3, 6 e 7.
- Dependência do Gauntlet para tentativas/reviews é explicitamente conferida na Task 3 antes de decidir qualquer adaptação; nenhum gate editorial é relaxado.

## Relatório — finding 6: coerência do status no queue legado

- Corrigido `_load_recovery_source` para exigir `queued` no primeiro stage canônico, `running`/`blocked` em qualquer stage canônico e `completed` com `current_stage: null`.
- Teste temporário RED reproduziu as quatro combinações incoerentes; recuperação rejeita cada uma antes de criar o destino e preserva os bytes da origem. A fila válida real continua aceita.
- Verificação: `python3 -m pytest tests/test_editorial_batch_runner.py tests/test_batch_skill.py -q` — 245 passed.
- Nenhuma operação de execução editorial foi feita.
