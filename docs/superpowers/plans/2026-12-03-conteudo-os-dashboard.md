# conteudo_os Dashboard Implementation Plan

> **Execution mode:** Use the Gauntlet Core contract and fresh isolated executor/reviewer tasks for each review cycle. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace per-batch HTML generation as the operational view with one local, interactive `research/topics/conteudo_os.html` covering pipeline work through `drafted`.

**Architecture:** Add a collector that combines active topics, signals, briefs, and drafts; render it into one static page using the existing topic card visual language. Keep the dated generator for historical reproduction, but remove its mandatory role from Block 1 and invoke the new generator after skills persist changes to displayed data.

**Tech Stack:** Python 3, PyYAML, stdlib `html`, `pathlib`, and browser-local JavaScript embedded in the generated HTML.

## Global Constraints

- The panel path is `research/topics/conteudo_os.html`.
- YAMLs by batch remain the source of truth and stay versioned; existing dated HTML files are preserved.
- The operational panel includes topics through `drafted`, plus `blocked`/`duplicate` gate outcomes and active signals not attached to a topic.
- `approved`, `published`, and `archived` topics are excluded and must disappear after regeneration.
- Topic YAML status is canonical; missing expected brief/draft artifacts are displayed as inconsistencies without editing state.
- The panel is static, works from `file://`, and needs no server, network, or browser-side persistence.
- Regeneration must happen after persisted changes and must never trigger another pipeline block.
- Invalid YAML or duplicate topic IDs fail before replacing the previously generated panel.
- Preserve all pre-existing user changes in the worktree; stage only task files in any implementation commits.

---

## File Map

- Create `scripts/conteudo_os_data.py` — discover active source files, load/validate them, associate signals/briefs/drafts with topics, and return a normalized data object.
- Create `scripts/generate_conteudo_os.py` — CLI entry point, page assembly, search/filter behavior, relative links, atomic output, and diagnostics.
- Modify `scripts/generate_topics_html.py` — expose reusable card rendering and update status styling/data attributes while retaining its dated-page CLI behavior.
- Create `tests/test_conteudo_os.py` — temporary-fixture coverage for aggregation, failure behavior, paths, and generated controls.
- Modify `tests/test_topics_html_contract.py` — replace the per-batch mandatory-output assertions with the singleton dashboard contract; retain tests for the historical CLI where relevant.
- Modify `AGENTS.md`, `README.md`, `mapa.md`, and `.agents/skills/score-opportunities/SKILL.md` — replace the operational per-batch HTML contract with the singleton panel contract.
- Modify `.agents/skills/discover-signals/SKILL.md`, `.agents/skills/cluster-signals/SKILL.md`, `.agents/skills/score-opportunities/SKILL.md`, `.agents/skills/research-topic/SKILL.md`, `.agents/skills/write-post/SKILL.md`, `.agents/skills/run-editorial-batch/SKILL.md`, `.agents/skills/develop-author-material/SKILL.md`, `.agents/skills/qa-draft/SKILL.md`, and `.agents/skills/publicar-linkedin/SKILL.md` — invoke the generator only after relevant persisted changes.

## Task 1: Collect and normalize dashboard data

**Files:**
- Create: `scripts/conteudo_os_data.py`
- Create: `tests/test_conteudo_os.py`

**Interfaces:**
- Produces `collect_dashboard_data(root: Path) -> DashboardData`.
- `DashboardData` contains `topics: list[DashboardTopic]`, `unassigned_signals: list[DashboardSignal]`, `all_signals: dict[str, DashboardSignal]`, `source_files: dict[str, Path]`, and `generated_at: datetime`.
- Each `DashboardTopic` retains the raw YAML mapping and adds resolved `topic_file: Path`, `signals: list[DashboardSignal]`, `brief_file: Path | None`, `draft_file: Path | None`, and `artifact_issues: list[str]`.
- Active YAML files are direct children matching `research/topics/topics_*.yaml` and `research/signals/signals_*.yaml`; archive subdirectories are excluded by construction.

- [ ] **Step 1: Write collector fixtures and expected states**

Create temporary topic/signal directories with two topic YAMLs from different dates; include `candidate`, `ready_for_research`, `researched`, `drafted`, `blocked`, `duplicate`, `approved`, `published`, and `archived`. Add attached and unattached signals, one `author_material` topic, a missing brief, a missing draft, and paths containing spaces. Assert active input discovery and per-topic artifact associations.

- [ ] **Step 2: Run the focused collector tests**

Run: `pytest tests/test_conteudo_os.py -q`

Expected: failures because `collect_dashboard_data` and its normalized data types do not exist yet.

- [ ] **Step 3: Implement deterministic collection and validation**

Load YAML with `yaml.safe_load`; treat an empty document as an empty mapping; require each topic document to expose a `topics` list. Index brief and draft files by topic ID and signal files by signal ID. Preserve every active topic status in the data object so the renderer can apply scope rules without rewriting inputs. Build `artifact_issues` for missing brief on `researched`/`drafted` and missing draft on `drafted`. Collect active signals not referenced by any active topic as `unassigned_signals`.

Raise `DashboardInputError` with the offending path for malformed YAML or invalid topic structure. Raise the same error with the repeated ID and both paths when active topic YAMLs contain a duplicate topic ID. Do not write output in this module.

- [ ] **Step 4: Run collector tests**

Run: `pytest tests/test_conteudo_os.py -q`

Expected: all collector cases pass, including exclusion of archived directories and detection of duplicate IDs.

- [ ] **Step 5: Commit the collector**

```bash
git add scripts/conteudo_os_data.py tests/test_conteudo_os.py
git commit -m "feat: collect conteudo_os dashboard data"
```

## Task 2: Render the single interactive HTML panel

**Files:**
- Create: `scripts/generate_conteudo_os.py`
- Modify: `scripts/generate_topics_html.py`
- Modify: `tests/test_conteudo_os.py`

**Interfaces:**
- Produces `build_conteudo_os_html(data: DashboardData, root: Path) -> str`.
- CLI is `python scripts/generate_conteudo_os.py`; it always writes `research/topics/conteudo_os.html` relative to the repository root.
- The existing `python scripts/generate_topics_html.py <topics-yaml>` remains valid and continues to create a dated historical page.

- [ ] **Step 1: Add renderer expectations**

Extend the fixture tests to require cards grouped by active status, exclude `approved`/`published`/`archived`, show unattached signals, retain gate and diversity explanations, show artifact issues, provide brief/draft links when present, and include search and status/pillar controls.

- [ ] **Step 2: Run the focused renderer tests**

Run: `pytest tests/test_conteudo_os.py -q`

Expected: failures for the missing renderer and CLI.

- [ ] **Step 3: Reuse the current visual language and render the dashboard**

Extend the existing card helper with optional artifact links and `data-status`, `data-pillar`, and searchable-text attributes. Keep old callers and old links working. Add styling for `researched` and `drafted`, an overview header with state counts, generation time, backlog link, grouped sections, unassigned-signal section, and explanatory artifact-issue indicators.

Generate local file links relative to `research/topics/conteudo_os.html` using resolved repository paths converted to POSIX separators. Escape all YAML-derived text and attribute values. Add embedded JavaScript that filters existing cards/signals by text, status, and pillar; controls must work without network access.

Write to a temporary file in the destination directory, flush and close it, then replace `conteudo_os.html` atomically. Input collection/render failures must leave any existing output untouched and return a nonzero CLI status with a concise diagnostic. Do not change input artifacts.

- [ ] **Step 4: Run focused renderer and historical-generator checks**

Run: `pytest tests/test_conteudo_os.py tests/test_topics_html_contract.py -q`

Expected: dashboard fixtures pass and dated generator compatibility remains intact.

- [ ] **Step 5: Commit the renderer**

```bash
git add scripts/generate_conteudo_os.py scripts/generate_topics_html.py tests/test_conteudo_os.py
git commit -m "feat: generate singleton conteudo_os dashboard"
```

## Task 3: Wire regeneration to persisted pipeline changes

**Files:**
- Modify: `.agents/skills/discover-signals/SKILL.md`
- Modify: `.agents/skills/cluster-signals/SKILL.md`
- Modify: `.agents/skills/score-opportunities/SKILL.md`
- Modify: `.agents/skills/research-topic/SKILL.md`
- Modify: `.agents/skills/write-post/SKILL.md`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Modify: `.agents/skills/qa-draft/SKILL.md`
- Modify: `.agents/skills/publicar-linkedin/SKILL.md`

**Interfaces:**
- Every invocation uses the same command: `python scripts/generate_conteudo_os.py`.
- Skills call it only after their relevant files/statuses have been persisted.

- [ ] **Step 1: Specify each hook point in the skill instructions**

Add a short finalization instruction at the point after signal/topic/brief/draft/status persistence. `write-post` generates after persistence when invoked directly; when it runs inside `run-editorial-batch`, the batch owns the final generation. Include author-material conversion only when explicitly saved. Include QA edits, approval, and discard after their final persisted state. Include publishing only after the confirmed publication/scheduling mutation and file/state updates. Do not generate for conversational-only author material, read-only consultation, or a failed operation that persisted no displayed change.

- [ ] **Step 2: Define batch behavior**

In `run-editorial-batch`, regenerate once after the queue finishes or is interrupted, including when an individual topic is blocked, so the panel reflects all checkpoints persisted in that run. Suppress the standalone `write-post` finalizer when called as an internal batch stage to avoid redundant generation. Do not add a call between internal stages and do not invoke the next pipeline block.

- [ ] **Step 3: Check instructions for ordering and boundaries**

Inspect each edited skill to confirm the generator runs after persistence, topics in `approved`/`archived` disappear after regeneration, and no hook introduces publication, scheduling, approval, or automatic block transitions.

- [ ] **Step 4: Commit hook instructions**

```bash
git add .agents/skills/discover-signals/SKILL.md .agents/skills/cluster-signals/SKILL.md .agents/skills/score-opportunities/SKILL.md .agents/skills/research-topic/SKILL.md .agents/skills/write-post/SKILL.md .agents/skills/run-editorial-batch/SKILL.md .agents/skills/develop-author-material/SKILL.md .agents/skills/qa-draft/SKILL.md .agents/skills/publicar-linkedin/SKILL.md
git commit -m "docs: refresh conteudo_os after pipeline changes"
```

## Task 4: Replace the operational per-batch HTML contract

**Files:**
- Modify: `AGENTS.md`
- Modify: `README.md`
- Modify: `mapa.md`
- Modify: `.agents/skills/score-opportunities/SKILL.md`
- Modify: `tests/test_topics_html_contract.py`

**Interfaces:**
- All operational references name `research/topics/conteudo_os.html` as the current dashboard.
- The dated generator is documented as a historical/reproduction utility only.

- [ ] **Step 1: Update the project contract**

In `AGENTS.md`, replace the per-leva HTML output and completion requirement with the single dashboard path and its regeneration contract. Keep YAML-by-leva outputs and the strict block boundaries unchanged.

- [ ] **Step 2: Update user-facing project documentation**

In `README.md` and `mapa.md`, point the scoring stage to the current dashboard. Remove language that says a new dated HTML is required or versioned with each topic YAML. Keep the YAML and backlog descriptions intact.

- [ ] **Step 3: Update scoring instructions and contract checks**

In `score-opportunities`, remove the dated-generator command from operational steps and instruct regeneration of the singleton dashboard after persistence. Update `test_topics_html_contract.py` so it checks the singleton contract, generator path, and continued versioning of YAML rather than requiring dated HTML per batch.

- [ ] **Step 4: Review project-wide references**

Run: `rg -n "topics_YYYY-MM-DD\.html|topics_\*\.html|generate_topics_html\.py" AGENTS.md README.md mapa.md .agents/skills scripts tests`

Expected: remaining dated HTML references are explicitly historical/reproduction-only or fixture/compatibility references; no skill requires creating a new dated page.

- [ ] **Step 5: Commit documentation and contract updates**

```bash
git add AGENTS.md README.md mapa.md .agents/skills/score-opportunities/SKILL.md tests/test_topics_html_contract.py
git commit -m "docs: replace per-batch html with conteudo_os"
```

## Task 5: End-to-end acceptance review

**Files:**
- Review: `scripts/conteudo_os_data.py`
- Review: `scripts/generate_conteudo_os.py`
- Review: `scripts/generate_topics_html.py`
- Review: all dashboard hook skills and contract documentation

- [ ] **Step 1: Run the dashboard and contract test set**

Run: `pytest tests/test_conteudo_os.py tests/test_topics_html_contract.py -q`

Expected: all cases pass; generator errors preserve the previous HTML.

- [ ] **Step 2: Generate the real panel from repository artifacts**

Run: `python scripts/generate_conteudo_os.py`

Expected: `research/topics/conteudo_os.html` is written and includes current active topics, their available signals/briefs/drafts, and unattached active signals. No dated HTML is written or modified by this command.

- [ ] **Step 3: Inspect the rendered local page**

Open `research/topics/conteudo_os.html` in a browser and verify layout, status grouping, counts, search/filter behavior, artifact paths with spaces, and removal of `approved`/`published`/`archived` topics. Confirm no console or broken-link errors for local artifacts.

- [ ] **Step 4: Review final diff and repository state**

Run: `git diff --check` and `git status --short`.

Expected: no whitespace errors; only dashboard implementation files plus pre-existing user changes are present. Do not stage or commit unrelated pre-existing files.

## Self-review against the approved spec

- Multi-leva aggregation, active/unassigned signals, author-material topics, current artifact links, state exclusions, interactivity, atomic output, and duplicate/malformed-input behavior are covered in Tasks 1 and 2.
- Regeneration after each relevant persisted change, including status transitions out of the panel and isolated batch failures, is covered in Task 3.
- The old HTML contract is replaced while historical YAML and dated pages remain intact in Task 4.
- Tests, real generation, local visual inspection, and failure preservation are covered in Tasks 1, 2, and 5.
- No placeholders or undefined interfaces remain; all pipeline hooks use the exact CLI `python scripts/generate_conteudo_os.py`.
