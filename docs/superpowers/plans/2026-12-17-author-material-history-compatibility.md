# Author-Material History Compatibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make author-origin topics compare against complete, deterministic editorial history and remain valid through all local stages after conversion.

**Architecture:** Add a shared topic-history loader that merges current and archived YAMLs, prefers current records, deduplicates identical archival snapshots, and uses a reviewed manifest for non-identical archived copies; unresolved conflicts fail closed. Use that catalog for novelty and diversity gates, complete verifiable missing diversity metadata in the historical corpus, then test an author-origin topic through dashboard, QA state, scheduling validation, and the post-confirmation file/topic move without touching LinkedIn.

**Tech Stack:** Python 3, PyYAML, pytest, existing YAML topic artifacts and editorial pipeline modules.

**Spec:** `docs/superpowers/specs/2026-12-17-author-material-history-compatibility-design.md`

## Global Constraints

- Compare author-origin topics with published and archived topics and active candidates using context, mechanism, actor, and change type.
- Keep novelty and diversity gates fail-closed; do not lower configured thresholds or auto-promote a rejected topic.
- Preserve existing topic IDs and fields; current root records take precedence over archival snapshots with the same ID.
- Do not invent diversity classifications. Unverifiable dimensions remain `unknown` and block any gate that depends on them.
- Keep author-origin topics outside `content/backlog.md`; do not create synthetic signals or scores.
- Resolve author-origin content by its explicit `draft_file` association.
- Tests must not interact with LinkedIn or perform real browser publication.
- Preserve the generated draft verbatim; do not edit or move its provisional copy during implementation.

## Review Focus

- **Same ID in current and archived files:** current root record wins; test this precedence.
- **Repeated identical archival snapshots:** catalog contains one record; test deduplication.
- **Conflicting archival records with the same ID:** catalog reports a blocking conflict rather than selecting arbitrarily; test fail-closed behavior.
- **Reviewed archived conflicts:** an explicit canonical-source manifest selects the reviewed record; test that the override is honored and invalid paths fail closed.
- **Published/archived history with incomplete diversity:** only verified backfills become comparable; unresolved `unknown` dimensions block conversion; test both cases.
- **Author-origin topic after conversion and move:** draft-to-topic resolution remains unique before and after `drafts/` → `published/`; test the complete local lifecycle.

---

### Task 1: Canonical topic-history catalog

**Files:**
- Create: `topic_history.py`
- Create: `research/topics/archive/topic-history-canonical.yaml`
- Create: `tests/test_topic_history.py`
- Modify: `novelty_gate.py`
- Test: `tests/test_novelty_gate.py`

**Interfaces:**
- Produces `load_topic_history(topics_dir: str | Path) -> TopicHistory`, where `TopicHistory` contains canonical records and structured blocking issues. A versioned manifest may select a reviewed source path for a non-identical archive-only duplicate.
- Produces `load_published_topics(topics_dir) -> dict[str, dict]` through the shared catalog, preserving its existing call contract.
- Current root `topics_*.yaml` records take precedence over archived snapshots. Identical archival copies deduplicate; conflicting archival-only copies for one ID are surfaced as issues.

- [x] **Step 1: Write failing catalog tests**

Add tests for current-root precedence, identical archive deduplication, conflicting archive records returning an issue without arbitrary selection, and a valid/invalid explicit archive-source override.

- [x] **Step 2: Run the focused tests and verify they fail**

Run: `pytest tests/test_topic_history.py -q`
Expected: FAIL because `topic_history.py` and `load_topic_history` do not exist.

- [x] **Step 3: Implement the canonical loader**

Implement deterministic traversal of root and archived topic files, preserve source paths, and report parse/identity conflicts. Keep existing YAML shapes supported (list and mapping). Validate manifest paths stay under `research/topics/archive/` and name existing topic files.

- [x] **Step 4: Route novelty history through the loader**

Update `novelty_gate.load_published_topics` to consume the canonical catalog; fail closed if a relevant identity conflict prevents a trustworthy published/archived map.

- [x] **Step 5: Verify catalog and novelty tests**

Run: `pytest tests/test_topic_history.py tests/test_novelty_gate.py -q`
Expected: PASS, including existing novelty behavior.

- [x] **Step 6: Commit the catalog**

```bash
git add topic_history.py novelty_gate.py tests/test_topic_history.py tests/test_novelty_gate.py
git commit -m "fix: load canonical topic history"
```

### Task 2: Complete verifiable historical diversity metadata

**Files:**
- Modify: `research/topics/archive/topic-history-canonical.yaml`
- Modify: canonical YAML files under `research/topics/archive/` identified by the Task 1 audit
- Test: `tests/test_topic_history.py`

**Interfaces:**
- Consumes canonical topic IDs and source paths from `load_topic_history`.
- Produces complete `diversity.context`, `diversity.mechanism`, `diversity.actor`, and `diversity.change_type` only where the existing title, question, thesis, evidence, or persisted analysis supports each value.
- Leaves unsupported dimensions as `unknown`; no fallback classification is invented.

- [x] **Step 1: Add a historical-corpus assertion**

Add a test that loads the repository history and reports the exact IDs and dimensions still missing for published/archived records. Current reconnaissance finds 101 unique published/archived IDs, 15 non-identical archive-only duplicate IDs, and 49 IDs missing one or more diversity dimensions under current-root precedence. Pin the exact baseline inventory before editing YAML.

- [x] **Step 2: Run the test and verify it identifies the current gap**

Run: `pytest tests/test_topic_history.py::test_published_archive_diversity_inventory -q`
Expected: FAIL with the current missing-metadata IDs and dimensions.

- [x] **Step 3: Backfill verified dimensions**

Resolve the 15 archive-only duplicate IDs by reviewing their source snapshots and recording the chosen path plus a short reason in the manifest. Update each canonical historical record supported by its existing evidence. Do not rewrite redundant snapshots or infer unsupported classifications.

- [x] **Step 4: Verify inventory and fail-closed behavior**

Run: `pytest tests/test_topic_history.py -q`
Expected: PASS with audited conflicts explicitly resolved and no missing diversity dimensions among published/archived records used for the strong gate. If a dimension truly cannot be verified, leave it `unknown`, report the exact blocker, and do not claim full compatibility.

- [x] **Step 5: Commit the metadata backfill**

```bash
git add research/topics/archive tests/test_topic_history.py
git commit -m "chore: complete verified topic diversity history"
```

### Task 3: Use canonical history in author conversion

**Files:**
- Modify: `author_topic.py`
- Modify: `tests/test_author_topic.py`

**Interfaces:**
- `author_topic._load_recent_topics(topics_dir)` consumes `load_topic_history` and returns the canonical published/archived and active comparison records.
- `create_author_topic(...)` keeps its public signature and existing result shape; novelty, diversity, closest topics, overlaps, and blocking reasons use the canonical records.

- [x] **Step 1: Add failing archived-history conversion tests**

Cover an archived topic in a nested archive directory influencing diversity distance, an archived topic influencing novelty validation, and an unresolved history issue blocking conversion without dropping or overwriting the draft/brief.

- [x] **Step 2: Run the focused tests and verify they fail**

Run: `pytest tests/test_author_topic.py -q`
Expected: the new nested-archive assertions fail against the current root-only loader.

- [x] **Step 3: Integrate author conversion with the catalog**

Replace the root-only `_load_all_topics` comparison path with the canonical loader. Persist closest-topic IDs, overlapping dimensions, and history issues in the existing diversity gate/block reasons.

- [x] **Step 4: Verify author conversion tests**

Run: `pytest tests/test_author_topic.py tests/test_novelty_gate.py tests/test_topic_history.py -q`
Expected: PASS; existing explicit-conversion, idempotency, and fail-closed contracts remain intact.

- [x] **Step 5: Commit author gate integration**

```bash
git add author_topic.py tests/test_author_topic.py
git commit -m "fix: gate author topics against archived history"
```

### Task 4: Verify the downstream author-topic lifecycle

**Files:**
- Create: `tests/test_author_topic_lifecycle.py`
- Reuse: `topic_artifacts.py`, `scripts/conteudo_os_data.py`, `linkedin_scheduling.py`, `scheduling_slots.py`

**Interfaces:**
- Consumes a topic created by `create_author_topic` with a real source signal and repository-relative draft/brief paths.
- Verifies the same topic ID resolves from its `draft_file` before and after a simulated human approval and confirmed local move.
- Does not change runtime APIs unless a test exposes a concrete incompatibility.

- [x] **Step 1: Write failing lifecycle test**

Create an eligible author topic, verify the dashboard model links its signal/draft/brief, resolve it for QA by `draft_file`, set `approved` only inside the test fixture to represent the human QA decision, validate an allowed schedule slot, simulate the already-confirmed local move, and assert the topic is `published` with its new path and the original topic ID.

- [x] **Step 2: Run the lifecycle test and verify the first incompatibility**

Run: `pytest tests/test_author_topic_lifecycle.py -q`
Expected: FAIL at the first unintegrated boundary with a specific assertion; no network or browser is used.

- [x] **Step 3: Make only the smallest downstream compatibility fix exposed by the test**

Do not refactor already-working consumers. Keep `draft_file` as the author-topic identity link and preserve the human approval and post-confirmation move gates.

- [x] **Step 4: Verify lifecycle and focused regressions**

Run: `pytest tests/test_author_topic_lifecycle.py tests/test_topic_artifacts.py tests/test_linkedin_scheduling_cli.py tests/test_scheduling_registry.py tests/test_scheduling_slots.py tests/test_conteudo_os.py -q`
Expected: PASS; author-origin topics resolve uniquely in drafts and published, and ordinary topics retain existing behavior.

- [x] **Step 5: Commit lifecycle coverage and any required compatibility fix**

```bash
git add tests/test_author_topic_lifecycle.py topic_artifacts.py linkedin_scheduling.py tests
git commit -m "test: verify author topic downstream lifecycle"
```

### Task 5: Full verification and documentation

**Files:**
- Modify: `docs/fluxo-operacao.md`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Test: complete repository test suite and documentation consistency tests

- [x] **Step 1: Document the canonical history and blocker behavior**

Clarify which records participate in novelty/diversity comparison, precedence for duplicated snapshots, and how unresolved historical dimensions block conversion.

- [x] **Step 2: Run targeted documentation and workflow tests**

Run: `pytest tests/test_editorial_quality_contract.py tests/test_documentation_consistency.py tests/test_active_documentation_consistency.py -q`
Expected: PASS with operational docs and skill contract aligned.

- [x] **Step 3: Run the full test suite**

Run: `pytest -q`
Expected: all tests PASS.

- [x] **Step 4: Review the final diff and commit documentation**

Confirm the provisional draft file was not modified or moved, no backlog or browser state changed, and no novelty/diversity threshold was weakened.

```bash
git add docs/fluxo-operacao.md .agents/skills/develop-author-material/SKILL.md
git commit -m "docs: clarify author topic history gates"
```
