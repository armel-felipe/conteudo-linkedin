# Keep conteudo_os Aligned with the Active Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the operational panel show only active topics through `drafted`, and provide a safe, explicit operation to archive every topic and associated draft that has not reached `approved` or `published`.

**Architecture:** Keep batch YAMLs as historical records and change pending topic statuses to `archived` in place. Add a dry-run-first archive CLI that preflights topic/draft mappings and destination collisions before applying status and file moves; regenerate the existing HTML panel after state changes. The project operating instructions will specify that this operation runs only on an explicit archive request.

**Tech Stack:** Python 3, PyYAML, pytest, existing generated HTML dashboard.

**Spec:** `docs/superpowers/specs/2026-12-15-conteudo-os-pipeline-archive-design.md`

## Global Constraints

- Never archive topics with status `approved` or `published`.
- Archive every other topic status, including `candidate`, `ready_for_research`, `researched`, `drafted`, `blocked`, and `duplicate`.
- Preserve signal YAMLs; unassigned discovered signals remain visible for clustering.
- Move associated drafts literally from `content/drafts/` to `content/arquived/`; never overwrite an existing destination.
- Keep historical topic YAMLs in place and preserve each topic's source/evidence fields.
- Regenerate `research/topics/conteudo_os.html` after successful archive writes; only include active topics through `drafted`.
- Do not trigger archiving automatically during signal discovery or panel generation.

## Review Focus

- Approved/published topics appear beside pending topics: test they remain unchanged and are excluded from the active panel.
- Revisited topics can pass novelty/diversity gates: test a ready revisited topic remains visible until an explicit archive request, then follows its status (archive all nonterminal topics per author instruction).
- Draft paths may be registered or legacy stem-derived: test both mappings move to `content/arquived/` and update `draft_file`.
- Destination collisions or invalid/out-of-repository draft paths: test the operation fails closed before changing any topic or file.
- Repeated explicit archive requests: test archived topics and already-moved drafts are handled idempotently without duplicate moves.

---

### Task 1: Render only active topics in the dashboard

**Files:**
- Modify: `scripts/generate_conteudo_os.py`
- Test: `tests/test_conteudo_os.py`

**Interfaces:**
- Consumes: `DashboardData` returned by `collect_dashboard_data`.
- Produces: dashboard sections for `candidate`, `ready_for_research`, `researched`, and `drafted`; unassigned signals remain unchanged.

- [x] **Step 1: Write the failing test**

Update `test_dashboard_groups_active_topics_and_renders_local_controls` so `candidate`, `ready_for_research`, `researched`, and `drafted` are rendered; assert `blocked`, `duplicate`, `approved`, `published`, and `archived` cards are absent; assert unassigned signals remain present. Add a ready topic with `novelty.verdict: revisited` to prove an eligible revisit is still rendered.

- [x] **Step 2: Run the focused test and verify the expected failure**

Run: `pytest tests/test_conteudo_os.py::test_dashboard_groups_active_topics_and_renders_local_controls -q`

Expected: FAIL because the current dashboard renders `blocked` and `duplicate`.

- [x] **Step 3: Implement the active status list**

In `scripts/generate_conteudo_os.py`, remove `blocked` and `duplicate` from `STATUS_ORDER` and their labels. Do not filter by novelty verdict; status/gate decisions determine whether a topic remains in the pipe.

- [x] **Step 4: Run the focused test**

Run: `pytest tests/test_conteudo_os.py::test_dashboard_groups_active_topics_and_renders_local_controls -q`

Expected: PASS; unassigned signals and valid revisited topics remain visible.

### Task 2: Add explicit, dry-run-first archive operation

**Files:**
- Create: `scripts/archive_unapproved_topics.py`
- Modify: `AGENTS.md`
- Test: `tests/test_archive_unapproved_topics.py`

**Interfaces:**
- Consumes: top-level `research/topics/topics_*.yaml` files and associated drafts in `content/drafts/`.
- Produces: a plan by default; with `--apply`, changes every topic except `approved`/`published` to `archived`, moves registered or legacy-mapped drafts to `content/arquived/`, and updates the topic's `draft_file`.
- CLI: `python scripts/archive_unapproved_topics.py [--apply] [--root PATH]`.

- [x] **Step 1: Write failing tests**

Add tests for:
  - default dry-run reports pending topics/drafts and makes no changes;
  - `--apply` archives every non-`approved`/`published` topic, including a `revisited` topic, while preserving `approved` and `published`;
  - registered `draft_file` and legacy `<topic_id>.md` draft mappings move to `content/arquived/`;
  - moved topics update `draft_file` while retaining other YAML fields and historical file location;
  - a pre-existing destination, invalid draft path, ambiguous mapping, or missing registered draft fails closed before any writes/moves;
  - a second apply is idempotent.

- [x] **Step 2: Run the new focused tests and verify the expected failures**

Run: `pytest tests/test_archive_unapproved_topics.py -q`

Expected: FAIL because the archive CLI does not exist.

- [x] **Step 3: Implement the CLI**

Implement a dry-run-first preflight. Resolve only paths inside the repository, use explicit `draft_file` mappings before the legacy stem convention, and check all destinations before applying any mutation. Update topic YAML atomically and move drafts without overwriting. An explicit `--apply` is required to mutate.

- [x] **Step 4: Document the explicit-request rule**

Update `AGENTS.md`: when the author asks to archive/clean the editorial pipe, run the archive operation for all topics not yet `approved`/`published` and their associated drafts; preserve signals; regenerate the operational panel. Do not run it automatically for discovery or research.

- [x] **Step 5: Run the archive tests**

Run: `pytest tests/test_archive_unapproved_topics.py -q`

Expected: PASS, including dry-run, fail-closed, and idempotence cases.

### Task 3: Apply the requested cleanup and regenerate the panel

**Files:**
- Modify: current `research/topics/topics_*.yaml` statuses and associated `draft_file` paths
- Move: associated posts from `content/drafts/` to `content/arquived/`
- Regenerate: `research/topics/conteudo_os.html`

- [x] **Step 1: Review the dry-run inventory**

Run: `python scripts/archive_unapproved_topics.py`

Expected: lists every topic/draft to archive and explicitly lists preserved `approved`/`published` topics; no files change.

- [x] **Step 2: Apply the explicitly requested archive**

Run: `python scripts/archive_unapproved_topics.py --apply`

Expected: all and only nonterminal topics are marked archived, associated drafts move without overwrites, and signals are unchanged.

- [x] **Step 3: Regenerate the panel**

Run: `python scripts/generate_conteudo_os.py`

Expected: exit 0 and write `research/topics/conteudo_os.html`.

- [x] **Step 4: Verify the resulting state**

Run focused tests, parse all top-level topic YAMLs, assert no non-`approved`/`published` topics remain non-archived, assert the archived drafts exist only under `content/arquived/`, and assert the generated panel contains active statuses plus unassigned signals but no blocked/duplicate/archived topic cards.

- [x] **Step 5: Run the project test suite**

Run: `pytest`

Expected: exit 0; report any pre-existing failures by test name rather than attributing them to this change.
