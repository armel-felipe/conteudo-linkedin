# Modo de reação a signal — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Allow the author to explicitly turn one existing signal and their own commentary into a researched LinkedIn draft without requiring clustering or backlog selection.

**Architecture:** Extend the existing author-topic persistence bridge with an optional validated `source_signal_id`, adding that real signal to the topic's `signals` list. Add Modo C to `develop-author-material`; keep its default conversational and its persisted conversion behind explicit author authorization, existing novelty/diversity gates, and human QA.

**Tech Stack:** Python 3, PyYAML, pytest, Markdown/YAML pipeline contracts.

**Spec:** `docs/superpowers/specs/2026-12-17-signal-reaction-mode-design.md`

## Global Constraints

- Modo C starts only when the author explicitly identifies a signal and asks to react to it.
- Comments and `discussion` from the author are perspective, not external evidence.
- The default result is conversational; no brief, topic, or draft is persisted without explicit conversion/saving intent.
- Persisted topics remain `origin: author_material`, link a real signal, pass novelty and diversity gates, start `drafted`, and stay out of the backlog.
- Never approve, publish, or schedule automatically.
- The normal `run-editorial-batch` selection/checkpoint contract does not change.

## Review Focus

- Missing or nonexistent source signal must fail closed before any topic write; test valid, missing, and invalid IDs.
- Existing author-material conversions with no signal must remain byte/behavior compatible; keep their current tests green.
- Source signal must appear as a real topic signal and be resolvable in the dashboard; test `signals: [source_signal_id]` and dashboard loading.
- Conversational Modo C must not implicitly persist anything; document and contract-test the explicit conversion boundary.
- An author's `discussion` or comments must never be presented as external evidence; contract-test this distinction in the skill.

---

### Task 1: Persist and validate an optional source signal on author topics

**Files:**
- Modify: `author_topic.py`
- Test: `tests/test_author_topic.py`
- Test: `tests/test_conteudo_os.py`

**Interfaces:**
- Consumes: Existing JSON request to `create_author_topic`.
- Produces: Optional `source_signal_id: str`; when present and valid, the persisted topic stores `source_signal_id` and `signals: [source_signal_id]`. When absent, existing behavior remains `signals: []`.

- [ ] **Step 1: Write failing tests** for valid signal linkage, nonexistent signal rejection without writes, and unchanged no-signal conversion.
- [ ] **Step 2: Run the focused tests** and confirm they fail because the request field is not accepted or validated.
- [ ] **Step 3: Implement optional signal validation and persistence** in `author_topic.py`; include the signal reference in idempotency comparison.
- [ ] **Step 4: Add a dashboard-data assertion** that the persisted signal reference resolves to the signal object rather than appearing as unassigned.
- [ ] **Step 5: Run focused tests**: `pytest tests/test_author_topic.py tests/test_conteudo_os.py -q`.

### Task 2: Define Modo C and its authorization boundaries

**Files:**
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Modify: `AGENTS.md`
- Modify: `mapa.md`
- Test: `tests/test_editorial_quality_contract.py`

**Interfaces:**
- Consumes: Modo C's `source_signal_id` contract from Task 1.
- Produces: Canonical instructions for selecting one signal, researching claims and counterpoints, treating author comments as perspective, conversational output by default, and explicitly gated persistence.

- [ ] **Step 1: Write failing contract tests** for Modo C trigger, source/comment distinction, explicit persistence, no backlog/batch, and continued human QA.
- [ ] **Step 2: Run those tests** and confirm the Modo C contract is absent.
- [ ] **Step 3: Document Modo C** in the author-material skill, including research, evidence tracking, critique/humanization, explicit conversion to `origin: author_material`, and `source_signal_id`.
- [ ] **Step 4: Update `AGENTS.md` and `mapa.md`** so the route is canonical and the existing batch flow remains unchanged.
- [ ] **Step 5: Run focused contract tests**: `pytest tests/test_editorial_quality_contract.py -q`.

### Task 3: Verify the integrated route

**Files:**
- Verify: `author_topic.py`
- Verify: `.agents/skills/develop-author-material/SKILL.md`
- Verify: `AGENTS.md`
- Verify: `mapa.md`
- Verify: `tests/test_author_topic.py`, `tests/test_conteudo_os.py`, `tests/test_editorial_quality_contract.py`

**Interfaces:**
- Consumes: Tasks 1–2.
- Produces: Verified canonical and persistence contracts for signal-based author reactions.

- [ ] **Step 1: Run all project tests** with `pytest`.
- [ ] **Step 2: Review the diff** for scope, user-authored changes, and consistency with the approved spec.
- [ ] **Step 3: Confirm no content artifact, backlog, approval, publication, or schedule was created or changed by implementation.**
