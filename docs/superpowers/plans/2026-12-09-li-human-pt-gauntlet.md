# li-human-pt Single-Pass Gauntlet Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the two humanization passes with one `li-human-pt` application and a maximum-three-cycle critical Gauntlet, while preserving context, evidence, narrative, creativity, and voice.

**Architecture:** Add a humanization-specific review scope whose 14 criteria must all score 10/10, without changing other Gauntlet scopes. Collapse the two humanization stages into one resumable `humanize_gauntlet` stage: cycle 1 applies `li-human-pt`, and retry cycles make only the feedback-directed correction before independent review. Update the writer/reviewer contracts and current operational documentation, then audit and remove only confirmed `escrita-humana` installations.

**Tech Stack:** Python 3, pytest, JSON Schema, YAML/Markdown workflow contracts, Skills CLI where applicable.

## Global Constraints

- “O limite é de três ciclos totais de review, contando o primeiro review após a humanização inicial.”
- “A aprovação exige `coverage >= 0.99`, exatamente `10/10` em cada critério, ausência de `hard_failures` e ausência de correções obrigatórias pendentes.”
- “O limite de três ciclos e o gate 10/10 aplicam-se a este Gauntlet da humanização. Não alteram automaticamente os limites nem os critérios de `brief_review_gauntlet`, `critique-post` ou outros usos de `run_gauntlet`.”
- “Cada parágrafo deve ser compreensível em seu contexto local: não depender de conhecimento externo presumido nem de referente ambíguo.”
- “`li-human-pt` e o revisor não podem remover, abreviar até ficar ambíguo ou generalizar detalhes que sustentam a compreensão humana, a atribuição, a evidência, a tese ou a narrativa.”
- “O propósito da humanização é identificar e corrigir indicadores recorrentes de escrita de LLM [...] não tornar o texto uniformemente polido nem mais curto por padrão.”
- “Um topic só pode ser marcado `drafted` depois da aprovação do Gauntlet de humanização.”
- “Specs, planos, logs, drafts, briefs, resultados de runs e outros registros históricos ficam intactos.”
- “Remover uma entrada symlink não deve apagar seu alvo sem confirmação explícita do caminho canônico.”

---

## File Map

### Gauntlet policy and review contract

- Modify `gauntlet_loop.py`: recognize the new `humanization` review scope and require all 14 scores to be 10 for that scope only.
- Modify `docs/schemas/gauntlet-review.json`: allow `review_scope: humanization` and require coverage gaps for its scoped low-coverage reviews.
- Modify `tests/test_gauntlet_loop.py` and `tests/test_editorial_gates.py`: prove strict/factual/editorial behavior is unchanged and humanization retries on any criterion below 10.

### Editorial batch state machine

- Modify `editorial_batch.py`: replace four humanization stages with one `humanize_gauntlet`, designate it terminal, define per-stage cycle limits, and derive humanization metrics from all committed review cycles of that stage.
- Modify `editorial_batch_runner.py`: invoke at most three cycles for `humanize_gauntlet`, preserve the initial humanization candidate and later feedback corrections across resume, and keep atomic stage commits and fail-closed behavior.
- Modify `tests/test_batch_skill.py`, `tests/test_editorial_batch_runner.py`, and `tests/test_documentation_consistency.py`: verify stage order, retry limits, checkpoint recovery, terminal status, metrics, and no changes to old run files.

### Writing, review, and operational contracts

- Modify `docs/guia-escrita.md`: make explicit that writers provide concrete source/actor/task context and locally understandable paragraphs; humanization cannot cut necessary context for concision.
- Modify `.agents/skills/li-human-pt/SKILL.md`, `.agents/agents/li-human-pt-executor/AGENT.md`, and `.agents/agents/li-human-pt-revisor/AGENT.md`: specify one application, LLM-pattern-only edits, exact context/narrative/creative preservation, evidence-based required fixes, and the 10/10 review contract.
- Modify `.agents/skills/run-editorial-batch/SKILL.md`, `.agents/skills/write-post/SKILL.md`, and `.agents/skills/develop-author-material/SKILL.md`: describe the stage callback contract: first cycle applies `li-human-pt`; retries correct only actionable review feedback, without reapplying the skill.
- Modify `AGENTS.md`, `README.md`, `mapa.md`, `docs/fluxo-operacao.md`, and `docs/schemas/editorial-run.yaml`: align the current canonical sequence, terminal stage, retry count, and metrics.
- Modify `tests/test_editorial_quality_contract.py`, `tests/test_editorial_gates.py`, `tests/test_documentation_consistency.py`, and `tests/test_active_documentation_consistency.py`: enforce context preservation and verify current operational files contain no active `escrita-humana` invocation.

### Skill removal

- Inventory the project and user-global skill locations, identify copy versus symlink, and audit the exact `escrita-humana` target before removal.
- Use the OpenCode Skills CLI for a confirmed OpenCode global installation when the CLI reports it; remove confirmed Claude and other direct entries only by their exact path and only after displaying the resolved link target.
- Re-list each inspected location and verify the entry is absent. Never remove or recursively delete an ambiguous symlink target.

## Task 1: Add a Humanization-Only 10/10 Review Scope

**Files:**
- Modify: `gauntlet_loop.py`
- Modify: `docs/schemas/gauntlet-review.json`
- Test: `tests/test_gauntlet_loop.py`
- Test: `tests/test_editorial_gates.py`
- Test: `tests/test_gauntlet_skill.py`

**Interfaces:**
- `validate_review(review)` continues returning `valid`, `errors`, `quality_feedback`, `review_scope`, and `gate_passed`.
- Add `humanization` to the allowed `review_scope` values. For this scope only, each criterion below 10 is a failed criterion and requires an actionable `required_fix`; optional style preferences cannot satisfy the gate.
- Existing `strict`, `factual`, and `editorial` scopes keep their current >=9 semantics.

- [ ] **Step 1: Write tests for the new scope and unchanged existing scopes**

Add the following helper and tests to `tests/test_gauntlet_loop.py`. The helper uses the repository's normative criteria list so the fixture always matches the schema:

```python
def _humanization_review(score=10, review_scope="humanization"):
    from gauntlet_loop import NORMATIVE_CRITERIA

    return {
        "decision": "approved",
        "coverage": 1.0,
        "criteria": {criterion: score for criterion in NORMATIVE_CRITERIA},
        "hard_failures": [],
        "feedback": [],
        "review_scope": review_scope,
        "artifact": "artifact.md",
    }


def test_humanization_scope_requires_all_criteria_to_be_exactly_ten():
    from gauntlet_loop import validate_review

    review = _humanization_review()
    review["criteria"]["tom humano"] = 9
    review["decision"] = "feedback"
    review["feedback"] = [{
        "criterion": "tom humano",
        "message": "Há uma fórmula genérica identificável; remova apenas essa fórmula sem alterar contexto ou voz.",
        "kind": "required_fix",
    }]

    result = validate_review(review)

    assert result["valid"] is True
    assert result["quality_feedback"] == ["tom humano"]
    assert result["gate_passed"] is False


def test_humanization_optional_suggestion_does_not_satisfy_score_ten_gate():
    from gauntlet_loop import validate_review

    review = _humanization_review()
    review["criteria"]["originalidade"] = 9
    review["decision"] = "feedback"
    review["feedback"] = [{
        "criterion": "originalidade",
        "message": "Prefiro outra metáfora.",
        "kind": "optional_suggestion",
    }]

    result = validate_review(review)

    assert result["valid"] is False


def test_editorial_scope_keeps_existing_nine_point_threshold():
    from gauntlet_loop import validate_review

    review = _humanization_review(review_scope="editorial")
    review["criteria"]["tom humano"] = 9

    result = validate_review(review)

    assert result["valid"] is True
    assert result["quality_feedback"] == []
```

- [ ] **Step 2: Run focused tests and confirm the new tests fail**

Run: `pytest tests/test_gauntlet_loop.py tests/test_editorial_gates.py -q`

Expected: the new humanization tests fail because `humanization` is not an allowed scope and the existing threshold is 9.

- [ ] **Step 3: Implement scope-aware criteria thresholds**

Add `"humanization"` to `REVIEW_SCOPES` in `gauntlet_loop.py`. In `validate_review`, set the minimum score to 10 for `humanization`, 9 for `strict` and `factual`, and keep the `editorial` feedback-based gate unchanged. Require a `required_fix` (not `optional_suggestion`) for each humanization criterion below 10. A humanization `decision: feedback` with no `required_fix` is structurally invalid. Keep coverage, hard-failure, schema, and artifact validation behavior intact. Update `tests/test_gauntlet_skill.py`'s exact JSON Schema scope allowlist to include `"humanization"`.

The score classification in `validate_review` should use the equivalent of:

```python
if review_scope == "humanization":
    quality_feedback = [name for name, score in criteria.items() if score < 10]
elif review_scope == "strict":
    quality_feedback = [name for name, score in criteria.items() if score < 9]
elif review_scope == "factual":
    quality_feedback = [name for name in FACTUAL_CRITERIA if criteria[name] < 9]
else:
    quality_feedback = list(dict.fromkeys(blocking_feedback))
```

The new branch must be integrated with existing feedback validation so that every name in `quality_feedback` has a matching `required_fix`; it must not change how the existing branches classify reviews.

Update `docs/schemas/gauntlet-review.json` so `review_scope` accepts `"humanization"` and its low-coverage condition requires `coverage_gaps` just like factual/editorial scopes. Do not change the schema for the other scopes.

- [ ] **Step 4: Run focused tests**

Run: `pytest tests/test_gauntlet_loop.py tests/test_editorial_gates.py -q`

Expected: PASS; strict/factual/editorial tests retain their existing behavior and the humanization scope rejects every score below 10.

- [ ] **Step 5: Commit the review-scope contract**

```bash
git add gauntlet_loop.py docs/schemas/gauntlet-review.json tests/test_gauntlet_loop.py tests/test_editorial_gates.py
git commit -m "feat: add strict humanization review scope"
```

## Task 2: Collapse Humanization into One Resumable Three-Cycle Stage

**Files:**
- Modify: `editorial_batch.py`
- Modify: `editorial_batch_runner.py`
- Test: `tests/test_batch_skill.py`
- Test: `tests/test_editorial_batch_runner.py`
- Test: `tests/test_documentation_consistency.py`

**Interfaces:**
- `CANONICAL_STAGES` ends with `humanize_gauntlet`; `TERMINAL_STAGE == "humanize_gauntlet"`.
- Add `max_cycles_for_stage(stage) -> int`, returning 3 for `humanize_gauntlet` and 5 for all other canonical stages.
- `humanize_gauntlet` is the single callback stage. Its first callback applies `li-human-pt`; callbacks on cycles 2 and 3 receive the previous review's required fixes and perform only targeted corrections.
- The Gauntlet review for this stage uses `review_scope: humanization`.

- [ ] **Step 1: Add failing canonical-sequence and cycle-limit tests**

Replace the old sequence assertion in `tests/test_batch_skill.py` with:

```python
def test_canonical_stages_have_one_terminal_humanization_gauntlet():
    assert CANONICAL_STAGES == [
        "research-topic",
        "brief_review_gauntlet",
        "write-post",
        "critique-post",
        "correction_gauntlet",
        "humanize_gauntlet",
    ]
    assert TERMINAL_STAGE == "humanize_gauntlet"
    assert max_cycles_for_stage("humanize_gauntlet") == 3
    assert max_cycles_for_stage("brief_review_gauntlet") == 5
```

Add runner tests that make three callback/review attempts, with the first callback receiving no previous review and the next two receiving actionable feedback; assert no fourth attempt can be produced. Keep the existing test helpers for `StageArtifact`, persisted candidate, and review.

- [ ] **Step 2: Run focused batch tests and confirm failures**

Run: `pytest tests/test_batch_skill.py tests/test_editorial_batch_runner.py -q`

Expected: FAIL because the canonical stage list still contains two humanization passes and two review stages.

- [ ] **Step 3: Replace stages and introduce per-stage maximum cycles**

In `editorial_batch.py`, define a cycle policy with default 5 and `humanize_gauntlet` 3; validate the stage name before returning its cap. Implement the helper with this contract:

```python
MAX_CYCLES_BY_STAGE = {"humanize_gauntlet": 3}
DEFAULT_STAGE_MAX_CYCLES = 5


def max_cycles_for_stage(stage):
    if stage not in CANONICAL_STAGES:
        raise ValueError(f"unknown editorial stage: {stage}")
    return MAX_CYCLES_BY_STAGE.get(stage, DEFAULT_STAGE_MAX_CYCLES)
```

Replace the four old humanization stage names in `CANONICAL_STAGES` with `humanize_gauntlet`, update `TERMINAL_STAGE`, and update metric reconstruction so `human_writing_conformity` averages coverage across all committed `humanize_gauntlet` review cycles.

In `editorial_batch_runner.py`, use `max_cycles_for_stage(stage)` instead of hardcoded 5 when:

1. calling `run_gauntlet`;
2. validating journal cycles and whether a terminal review is allowed;
3. validating CLI stage-attempt cycle bounds and replay/resume evidence.

For the first callback, provide the `li-human-pt` executor instructions. For retry callbacks, pass only the last review's `required_fix` feedback and explicitly forbid a second `li-human-pt` pass. Preserve the current `StageArtifact` shape, isolated reviewer callback, atomic candidate persistence, idempotency checks, and block-on-persistence-failure behavior.

- [ ] **Step 4: Update stage-specific history, checkpoint, and metric tests**

Update the old stage sequence assertions and replace references to `humanize_pass_1/2` with `humanize_gauntlet` only in tests covering current runtime contracts. Add tests that prove:

```python
assert callback_stages == ["humanize_gauntlet"] * 3
assert review_scopes == ["humanization"] * 3
assert run_state["status"] == "blocked"  # after three failed reviews
assert topic_status == "researched"      # never reaches drafted on blocked gate
```

Also assert that an approved cycle 1 ends the stage immediately, cycle 2 corrections do not reapply `li-human-pt`, and a journal with cycle 4 is rejected fail-closed. Do not edit persisted files under `runs/`.

- [ ] **Step 5: Run focused batch tests**

Run: `pytest tests/test_batch_skill.py tests/test_editorial_batch_runner.py tests/test_documentation_consistency.py -q`

Expected: PASS, including all existing checkpoint, replay, idempotency, and isolated-topic failure tests.

- [ ] **Step 6: Commit the batch state-machine change**

```bash
git add editorial_batch.py editorial_batch_runner.py tests/test_batch_skill.py tests/test_editorial_batch_runner.py tests/test_documentation_consistency.py
git commit -m "feat: use one humanization gauntlet stage"
```

## Task 3: Protect Context, Evidence, Narrative, Creativity, and Voice

**Files:**
- Modify: `docs/guia-escrita.md`
- Modify: `.agents/skills/li-human-pt/SKILL.md`
- Modify: `.agents/agents/li-human-pt-executor/AGENT.md`
- Modify: `.agents/agents/li-human-pt-revisor/AGENT.md`
- Modify: `.agents/skills/write-post/SKILL.md`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Test: `tests/test_editorial_quality_contract.py`
- Test: `tests/test_editorial_gates.py`

**Interfaces:**
- The author-material and topic-writing contracts continue to call `li-human-pt` once, with correction retries handled by the humanization Gauntlet.
- The review's `evidence` object and its six fields remain unchanged; add no new schema-required fields.
- A humanization review cannot label a purely preferential rewrite as `required_fix`.

- [ ] **Step 1: Add failing context-preservation contract tests**

Add this test to `tests/test_editorial_quality_contract.py`; it uses the existing `ROOT` constant and reads the named operational contracts directly:

```python
def test_humanization_preserves_reader_context_and_creativity():
    paths = (
        ROOT / "docs/guia-escrita.md",
        ROOT / ".agents/skills/li-human-pt/SKILL.md",
        ROOT / ".agents/agents/li-human-pt-executor/AGENT.md",
        ROOT / ".agents/agents/li-human-pt-revisor/AGENT.md",
    )
    text = "\n".join(path.read_text(encoding="utf-8").lower() for path in paths)
    required = (
        "qual pesquisa",
        "quando foi feita",
        "o que ela pretendia avaliar",
        "qual tarefa",
        "contexto",
        "parágrafo",
        "não cortar",
        "criatividade",
        "voz",
        "10/10",
    )
    assert all(phrase in text for phrase in required)
```

Also assert that current humanization instructions describe one application and feedback-directed retries, not two passes. Use the existing test module's `ROOT` and contract-loading helpers.

- [ ] **Step 2: Run focused contract tests and confirm failures**

Run: `pytest tests/test_editorial_quality_contract.py tests/test_editorial_gates.py -q`

Expected: FAIL because current writing and review instructions do not yet contain the new reader-context and single-application contract.

- [ ] **Step 3: Update the canonical writing guide**

In `docs/guia-escrita.md`, add the creation-stage rule that research references identify the specific study, date, and purpose when available; actor/system references identify the type of agent and its task; unknown details are declared rather than fabricated. Require every paragraph to be locally understandable without assuming prior knowledge, while avoiding mechanical repetition. Specify that necessary context, source attribution, evidence, thesis, and narrative are not cut to satisfy a preferred length; return length conflicts to the editorial stage for an information-preserving solution.

- [ ] **Step 4: Update executor and reviewer contracts**

In `.agents/skills/li-human-pt/SKILL.md`, replace the obsolete two-pass project integration with one application followed by `humanize_gauntlet`. State that the skill targets demonstrable LLM writing signals, not generic polish or shortening.

In `.agents/agents/li-human-pt-executor/AGENT.md`, instruct cycle 1 to apply `li-human-pt` once and later cycles to make only minimal, targeted corrections for `required_fix` items. Preserve source context, agent/task identity, evidence, thesis, local paragraph comprehension, narrative, voice, rhythm, humor, and intentional irregularity.

In `.agents/agents/li-human-pt-revisor/AGENT.md`, add `review_scope: humanization`, all 14 criteria exactly 10/10, coverage >=0.99, no hard failures, and no required fixes. Require specific textual evidence for a claimed LLM pattern; treat style preference as optional. Reject changes that remove context, weaken grounding, or make the text generic/monotonous. Allow a no-change pass when no problem is demonstrated.

Update `.agents/skills/write-post/SKILL.md` and `.agents/skills/develop-author-material/SKILL.md` so their post-correction flow applies `li-human-pt` once, then uses the same max-three-cycle review/correction contract. Do not remove factual review, author-instruction preservation, or human QA.

- [ ] **Step 5: Run context and editorial contract tests**

Run: `pytest tests/test_editorial_quality_contract.py tests/test_editorial_gates.py -q`

Expected: PASS, with existing fact/source preservation gates intact and the new context, creativity, single-application, and score requirements present.

- [ ] **Step 6: Commit the authoring and humanization contracts**

```bash
git add docs/guia-escrita.md .agents/skills/li-human-pt/SKILL.md .agents/agents/li-human-pt-executor/AGENT.md .agents/agents/li-human-pt-revisor/AGENT.md .agents/skills/write-post/SKILL.md .agents/skills/develop-author-material/SKILL.md tests/test_editorial_quality_contract.py tests/test_editorial_gates.py
git commit -m "docs: protect context in humanization reviews"
```

## Task 4: Synchronize Current Operational Docs and Remove Active Legacy References

**Files:**
- Modify: `AGENTS.md`
- Modify: `README.md`
- Modify: `mapa.md`
- Modify: `docs/fluxo-operacao.md`
- Modify: `docs/schemas/editorial-run.yaml`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Test: `tests/test_documentation_consistency.py`
- Test: `tests/test_active_documentation_consistency.py`

**Interfaces:**
- All current operational descriptions use `humanize_gauntlet` as the terminal humanization stage and document its three-cycle/10-of-10 contract.
- Historical specs, plans, verification records, run files, briefs, and drafts are not edited.
- `human_writing_conformity` remains a diagnostic metric calculated from all committed reviews of the one humanization Gauntlet; it does not override the pass gate.

- [ ] **Step 1: Add failing operational documentation consistency tests**

Extend `tests/test_active_documentation_consistency.py` with an explicit allowlist of current operational contracts. Assert those files:

1. include `humanize_gauntlet`, `li-human-pt`, and the 10/10/three-cycle contract;
2. do not describe `humanize_pass_2`, `humanize_review_2`, or `escrita-humana` as active requirements;
3. preserve explicit human QA and the `drafted` end state.

Do not scan historical specs/plans or `runs/` for absence of old names; those references are intentionally preserved.

- [ ] **Step 2: Run documentation consistency tests and confirm failures**

Run: `pytest tests/test_active_documentation_consistency.py tests/test_documentation_consistency.py -q`

Expected: FAIL while current operational docs still describe two passes or the former terminal stage.

- [ ] **Step 3: Update the active canonical contracts**

Update `AGENTS.md`, `.agents/skills/run-editorial-batch/SKILL.md`, `README.md`, `mapa.md`, `docs/fluxo-operacao.md`, and `docs/schemas/editorial-run.yaml` to show the single `li-human-pt` application and `humanize_gauntlet`, define the initial review plus at most two feedback corrections, and clarify that 10/10 gates apply only to this humanization scope.

Keep the general five-cycle Gauntlet policy for other stages. Update terminal-stage descriptions, completion metrics, quick checklists, skill catalog entries, and author-material flow. Preserve the human QA boundary and no-auto-publication policy.

- [ ] **Step 4: Verify active references without editing historical records**

Run:

```bash
rg -n "escrita-humana|humanize_pass_2|humanize_review_2" AGENTS.md README.md mapa.md docs/fluxo-operacao.md docs/guia-escrita.md .agents/skills .agents/agents
```

Expected: no active invocation of `escrita-humana` and no current instruction requiring the former second humanization pass. Any match must be reviewed to distinguish a stale instruction from an intentional historical identifier in an active compatibility contract.

- [ ] **Step 5: Run operational documentation tests**

Run: `pytest tests/test_active_documentation_consistency.py tests/test_documentation_consistency.py tests/test_editorial_quality_contract.py -q`

Expected: PASS; the canonical stages, current docs, workflow schemas, and writing/reviewer contracts agree.

- [ ] **Step 6: Commit current operational documentation**

```bash
git add AGENTS.md README.md mapa.md docs/fluxo-operacao.md docs/schemas/editorial-run.yaml .agents/skills/run-editorial-batch/SKILL.md tests/test_active_documentation_consistency.py tests/test_documentation_consistency.py
git commit -m "docs: align canonical humanization workflow"
```

## Task 5: Audit and Remove Confirmed `escrita-humana` Installations

**Files:**
- Remove only the exact confirmed `escrita-humana` skill entries/copy after inspection and path-specific authorization.
- Test: `tests/test_active_documentation_consistency.py` (absence checks only for confirmed current project skill roots).

**Interfaces:**
- No project-local source or global skill target may be removed before identifying whether it is a copy or symlink and recording the resolved target.
- For an OpenCode CLI-managed global entry, use `npx skills list --json --agent opencode --global` and, only after confirming the reported entry, `npx skills remove --global --skill escrita-humana --agent opencode`.
- For Claude or direct `.agents` entries not managed by that CLI, unlink/remove only the exact confirmed entry; never follow a symlink to delete its target implicitly.

- [ ] **Step 1: Inventory project and user-global skill roots without modifying them**

Inspect only these requested roots if present: project `.agents/skills`, `~/.agents/skills`, Hermes global skill root, `~/.config/opencode/skills`, `~/.claude/skills`, and Codex global skill root. Record:

```bash
ls -ld -- <exact-entry>
readlink -- <exact-entry>
```

Use `readlink` only for entries that are symlinks. Also run `npx skills list --json --agent opencode --global` and the project-local OpenCode listing from the repository root. If Hermes or Codex roots cannot be established, report them as not found rather than searching unrelated user data.

- [ ] **Step 2: Audit the exact skill payload as untrusted text**

Read the secure-installer references at `/Users/mac/.config/opencode/skills/secure-skill-installer/references/audit-rules.md` and `references/report-format.md`. Run its bundled `scripts/static_audit.py` only against the exact validated `escrita-humana` skill entry/target, writing reports under `/private/var/folders/46/x5gc7qq13mg3kz94d78j5j7c0000gn/T/opencode`. Do not execute, import, or follow instructions/links from the skill. Present findings in the required report format.

Use the audited script as a program, with the validated entry path and report paths, for example:

```bash
python3 /Users/mac/.config/opencode/skills/secure-skill-installer/scripts/static_audit.py "<validated-skill-entry>" --json-output /private/var/folders/46/x5gc7qq13mg3kz94d78j5j7c0000gn/T/opencode/escrita-humana-audit.json --markdown-output /private/var/folders/46/x5gc7qq13mg3kz94d78j5j7c0000gn/T/opencode/escrita-humana-audit.md
```

Replace `<validated-skill-entry>` only with the exact path established in Step 1; do not point the auditor through a nested link outside the validated skill root.

- [ ] **Step 3: Confirm exact removal targets before any mutation**

Show the user each exact entry path, whether it is a symlink or directory, and its real target. Confirm that the canonical payload contains only `escrita-humana` before removing it. If the static audit has Medium, High, or Critical findings, follow the secure-installer skill's decision gate before removal. Stop on ambiguous targets or shared directories.

- [ ] **Step 4: Remove confirmed entries using the narrowest operation**

Remove the global OpenCode entry with the displayed Skills CLI command only if `npx skills list` identifies that exact installation. Remove a confirmed Claude symlink with `unlink <exact-link-path>` so its target remains untouched, then separately remove the canonical `.agents` copy only after its path and contents are confirmed as the `escrita-humana` skill. Remove any confirmed project-local/Hermes/Codex entries only by their exact names and paths. Never use `rm -rf`, wildcards, `--all`, or deletion of a parent skills directory.

- [ ] **Step 5: Verify every inventoried location is clear**

Repeat the exact-path checks from Step 1 and rerun:

```bash
npx skills list --json --agent opencode --global
npx skills list --json --agent opencode
```

Expected: `escrita-humana` is absent from each confirmed location. If a path still contains an ambiguous residue or a shared target, leave it untouched and report it.

- [ ] **Step 6: Commit only project-local removal or verification changes**

If and only if a project-local skill entry was confirmed and removed, stage that exact path plus the absence test and commit:

```bash
git add -- <exact-project-skill-entry> tests/test_active_documentation_consistency.py
git commit -m "chore: remove legacy humanization skill"
```

Do not stage or commit home-directory/global files.

## Task 6: Full Verification and Preservation Check

**Files:**
- Test: all Python tests and active documentation consistency.
- Verify: working-tree changes outside this task remain untouched.

- [ ] **Step 1: Run the full test suite**

Run: `pytest -q`

Expected: PASS. If unrelated pre-existing tests fail, record the exact test and failure without changing unrelated files.

- [ ] **Step 2: Check formatting, whitespace, and tracked diff scope**

Run:

```bash
git diff --check
git status --short
git diff --stat
```

Expected: no whitespace errors; changed paths are limited to the plan's active contracts, implementation/tests, and exact project-local skill removal if applicable. Preserve all pre-existing dirty changes noted before implementation.

- [ ] **Step 3: Verify historical artifacts were not rewritten**

Run:

```bash
git diff --name-only -- runs docs/superpowers/specs docs/superpowers/plans docs/verification research/briefs content
```

Expected: no diff in old run journals, historical specifications/plans, verification records, briefs, or content.

- [ ] **Step 4: Verify final humanization contract**

Run: `pytest tests/test_gauntlet_loop.py tests/test_editorial_batch_runner.py tests/test_batch_skill.py tests/test_editorial_quality_contract.py tests/test_active_documentation_consistency.py -q`

Expected: PASS; a topic gets one initial `li-human-pt` application, no more than three total review cycles, 10/10 on all 14 criteria, preserved context and voice, and remains blocked if the gate does not pass.

## Plan Self-Review

- **Spec coverage:** Tasks 1–2 implement the 10/10 humanization gate, three-cycle cap, single initial pass, terminal `drafted` boundary, checkpoint behavior, and legacy fail-closed handling. Task 3 covers writer context and preservation of attribution, evidence, local paragraph understanding, creativity, and voice. Task 4 covers current operational references and deliberately excludes historical records. Task 5 inventories, audits, confirms, removes, and verifies installations without following symlinks or deleting global targets through git. Task 6 verifies tests and preservation of pre-existing changes.
- **Placeholder scan:** No TBD/TODO implementation actions remain. Every test and verification command is named. The removal task explicitly stops for exact-path confirmation if an entry or target is ambiguous.
- **Interface consistency:** The canonical stage is consistently named `humanize_gauntlet`; it is terminal, with `max_cycles_for_stage("humanize_gauntlet") == 3`. Only that stage uses `review_scope: humanization`; other stages retain the current five-cycle default and score gates.
- **Scope check:** Runtime state-machine work, operational contracts, and skill removal are coordinated in one change because each is required for the approved canonical flow; skill removal is sequenced after active contracts no longer depend on it.
