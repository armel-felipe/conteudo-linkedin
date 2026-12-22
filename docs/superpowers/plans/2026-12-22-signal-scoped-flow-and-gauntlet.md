# Signal-Scoped Editorial Flow and Gauntlet Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make current user intent, signal-only work, review validation, and reported run status agree so a signal request cannot drift into an unrelated batch.

**Architecture:** Keep request routing in the project/skill contracts and keep the runner's persistence schema unchanged. Reject incomplete factual reviews at the validation boundary before they write a cycle journal; test that the same cycle remains available.

**Tech Stack:** Markdown contracts, Python, pytest.

**Spec:** `docs/superpowers/specs/2026-12-22-signal-scoped-flow-and-gauntlet-design.md`

## Global Constraints

- The latest explicit human request defines scope; summaries and checkpoints are context, not authorization.
- A request about one signal may compare relevant signals/history, but must not process the whole batch.
- Start or resume `run-editorial-batch` only after an explicit current request to run or resume a batch.
- Preserve novelty and diversity gates and all Block 1/2/QA/publication boundaries.
- Factual reviews require coverage >=0.99 and scores >=9 on credibility, evidence use, hallucination risk, and source traceability.
- Never edit runner journals, state, or manifests manually.
- Preserve unrelated working-tree changes; do not commit this task.

## Review Focus

- A stale summary names a batch while the newest request names one signal; the signal must win.
- A technical `next` action is reported as an offered next step, not as proof that an executor started or a checkpoint committed.
- A temporary artifact is not described as a canonical brief/draft or persisted checkpoint.
- Every factual criterion below 9/10 has a matching required fix before the attempt is journaled.
- Coverage below 0.99 has a required fix associated with a declared coverage gap before the attempt is journaled.

---

### Task 1: Make signal scope and batch resumption unambiguous

**Files:**
- Modify: `AGENTS.md`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Modify: `README.md`
- Modify: `mapa.md`
- Modify: `docs/fluxo-operacao.md`
- Test: `tests/test_editorial_quality_contract.py`

**Interfaces:**
- The project contract is authoritative for request scope; the batch skill describes the batch-specific invocation guard.
- Signal discussion remains distinct from Modo C (author reaction/draft) and from a batch run.

- [x] **Step 1: Write failing contract tests** for current-request precedence, no implicit batch resume for a signal-specific request, explicit separation of signal discussion/reaction/lote, and truthful labels for next action versus in-progress/temporary/persisted state.
- [x] **Step 2: Run the targeted tests** with `pytest -q tests/test_editorial_quality_contract.py -k 'signal_scope or batch_resume or execution_status'` (2 failed before the docs change).
- [x] **Step 3: Add the request-routing rule** to `AGENTS.md` and the batch invocation guard to `.agents/skills/run-editorial-batch/SKILL.md`; make clear that checkpoint existence alone does not authorize `next`.
- [x] **Step 4: Align the user-facing route descriptions** in `README.md`, `mapa.md`, and `docs/fluxo-operacao.md`, distinguishing signal-level discussion, explicit reaction/post, and explicit batch execution.
- [x] **Step 5: Re-run the targeted contract tests** (2 passed) and `git diff --check`.

**Expected result:** The same request is routed consistently across project instructions, skills, and user-facing docs, and run status is not overstated.

### Task 2: Validate factual-review completeness before journaling

**Files:**
- Modify: `gauntlet_loop.py`
- Test: `tests/test_editorial_gates.py`
- Test: `tests/test_editorial_batch_runner.py`
- Test: `tests/test_gauntlet_loop.py`

**Interfaces:**
- `validate_review(review) -> dict` remains the shared validation API.
- `attempt_stage(...)` remains the only CLI attempt path; invalid input must fail before cycle journal/state mutation.

- [x] **Step 1: Write failing tests** that factual scores below 9 require a `required_fix` for each failed factual criterion, and coverage below 0.99 requires a `required_fix` matching a declared coverage gap.
- [x] **Step 2: Write a failing runner test** showing an incomplete factual review is rejected before persistence and `next_action` still returns the same topic, stage, and cycle.
- [x] **Step 3: Run the focused tests** with `pytest -q tests/test_editorial_gates.py tests/test_editorial_batch_runner.py -k 'factual or declared_gap'` (3 regressions reproduced before the fix; 6 focused tests passed after).
- [x] **Step 4: Implement validation** in `validate_review` so the factual contract and scoped coverage-gap contract are checked before `attempt_stage` writes a candidate or journal; do not change thresholds or synthesize reviewer feedback.
- [x] **Step 5: Update the Gauntlet test for early coverage-contract rejection, re-run the focused tests, and then the complete Python suite** with `pytest -q` (816 passed).

**Expected result:** A malformed/incomplete review is rejected without consuming a cycle; a corrected review can be submitted at the same checkpoint.

## Completion

- Run `git diff --check` and inspect the full diff, preserving unrelated changes.
- Verify the JavaScript suite with `npm test` (29 passed).
- Do not commit; the checkout already contains unrelated user changes.
- Move this item from active to completed in `docs/roadmap.md` only after all task checks pass.

## Final review

- Independent review found one Important ambiguity in the operation diagram:
  signal debate analysis and author reaction were not separate entry paths, and
  Mode C conversion did not explicitly say “transform the reaction into a post
  and save it.”
- Fixed in one pass by adding distinct diagram branches and a contract test.
  `test_operation_diagram_separates_signal_discussion_from_author_reaction`
  failed before the change and passed after; final suite: 816 Python tests and
  29 Node tests passed. Per the execution process, no second review was dispatched.
