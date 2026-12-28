# Editorial Review Retry and Recovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make malformed factual-review output recoverable without losing the topic, and ensure a first-stage blocked run can be safely recovered and resumed.

**Architecture:** Keep the strict evidence gate and canonical journals unchanged. Return an explicit, non-mutating `review_retry` result when review-only validation fails; update the batch procedure to request one fresh review of the unchanged artifact before blocking. Accept the runner's existing first-stage recovery state as a valid, lineage-linked initial state.

**Tech Stack:** Python 3, pytest, YAML run manifests, Markdown operational skill.

**Spec:** `AGENTS.md` and `.agents/skills/run-editorial-batch/SKILL.md`.

## Global Constraints

- The runner remains the only writer of manifests, state, events, and Gauntlet journals.
- Invalid review evidence never commits an artifact or advances a stage.
- Recovery creates a new lineage-linked run; the blocked source run remains unchanged.
- The batch ends at `drafted`; it never approves or publishes.
- A reviewer may regenerate a review but the orchestrator must not repair or invent review content.

## Review Focus

- Invalid literal anchors return a retryable review result before any journal or checkpoint mutation.
- A corrected review retries the same stage, cycle, and exact artifact.
- Hard failures take precedence over retryable evidence-format defects and are preserved as terminal failure reasons.
- Review retry is signaled only after artifact, queue, cycle, journal, path, and orphan-evidence preflights pass.
- First-stage recovery with no approved prefix is resumable via `next`.
- Recovered lineage is validated against the blocked source and can resume a complete first-stage intent.
- Later-stage recovery still imports only the approved canonical prefix and preserves source bytes.

---

### Task 1: Make review-contract failures explicitly retryable

**Files:**
- Modify: `editorial_batch_runner.py`
- Test: `tests/test_editorial_batch_runner.py`

**Interfaces:**
- `attempt_stage(...)` continues to raise a `ValueError`-compatible typed exception for invalid review-only output.
- CLI `attempt` returns `{"status":"review_retry", ...}` for that exception without writing run state.

- [x] **Step 1: Write the failing test**
  - Cover an invalid literal anchor through the CLI.
  - Assert `status == "review_retry"`, stage/cycle are unchanged, and every run file remains byte-identical.
- [x] **Step 2: Run the targeted test and verify the expected failure**
- [x] **Step 3: Implement the typed retryable review error and structured CLI response**
- [x] **Step 4: Run the targeted test and verify it passes**

### Task 2: Make first-stage recovery resumable

**Files:**
- Modify: `editorial_batch_runner.py` or `editorial_batch.py` only where the validated recovery invariant requires.
- Test: `tests/test_editorial_batch_runner.py`

**Interfaces:**
- A recovered run blocked at `research-topic`, with no completed stages and no checkpoint, is a valid initial recovery state only when the manifest proves the recovery lineage and the queue points to the canonical first stage.

- [x] **Step 1: Add a failing test using a real blocked-first-stage fixture**
  - Recover to a new run and assert `next_action` returns `research-topic`, cycle 1.
  - Assert the original run remains byte-identical.
- [x] **Step 2: Run the targeted test and verify it fails with the checkpoint error**
- [x] **Step 3: Implement the narrow recovery-state validation**
- [x] **Step 4: Run the targeted recovery tests and verify they pass**

### Task 3: Document and test the bounded review-retry procedure

**Files:**
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Test: `tests/test_batch_skill.py`

**Interfaces:**
- A `review_retry` result requires one fresh reviewer response against the unchanged artifact, same run/topic/stage/cycle, followed by `attempt` again; retain the exact temporary payload until retry resolution.
- The orchestrator must not alter review evidence itself.
- If a review includes hard failures, do not replace it with a fresh approval; preserve its failure reasons and use the non-retryable block path.
- If the fresh review is still invalid or unavailable, record the failure through `block`; persistence errors and divergent journals remain inspection-only.

- [x] **Step 1: Add a failing skill-contract test for the bounded retry rule**
- [x] **Step 2: Run it and verify the expected failure**
- [x] **Step 3: Update the procedure and add the exact `review_retry` handling**
- [x] **Step 4: Run the skill-contract test and verify it passes**

### Task 4: Harden review preflight and recovery lineage

**Files:**
- Modify: `editorial_batch_runner.py`
- Modify: `gauntlet_loop.py`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Test: `tests/test_editorial_batch_runner.py`
- Test: `tests/test_batch_skill.py`

**Interfaces:**
- Review-only retry/block classifications occur only after read-only state, action, cycle, artifact, path, journal, and orphan checks.
- A first-stage recovered run is accepted only with exact source-block provenance and either no new events or one valid first-stage intent.
- `review_retry` retains the original artifact and payload; `review_block` exposes structured hard-failure reasons for the blocking call.

- [x] **Step 1: Write failing tests for hard-failure precedence and preflight ordering**
- [x] **Step 2: Run the tests and verify the expected failures**
- [x] **Step 3: Write failing tests for strict recovery lineage and complete/incomplete pending intents**
- [x] **Step 4: Run the tests and verify the expected failures**
- [x] **Step 5: Implement the narrow retry/block and recovery validation**
- [x] **Step 6: Update the procedure for hard failures, temp retention, and read-only errors**
- [x] **Step 7: Run targeted regression tests**

### Task 5: Verify the complete regression suite

**Files:**
- No additional source changes unless a regression test identifies a defect.

- [x] Run the focused runner and skill tests.
- [x] Run the complete pytest suite.
- [x] Report any unrelated pre-existing failures without hiding them.

### Follow-up hardening and verification (2026-12-28)

- `gauntlet_loop._number` rejects JSON numeric values too large for `math.isfinite` without leaking `OverflowError`; `test_review_retry_classification_follows_hard_failure_and_preflight` covers the oversized-number review as retryable.
- First-stage recovery rejects a symlinked source `topics` parent before reading state; `test_recovered_first_stage_rejects_symlinked_source_state_parent` covers the unsafe path.
- Recovery rejects any unmatched source-topic intent, not only an intent for the blocked stage; `test_recover_first_stage_rejects_later_stage_orphan_intent` verifies recovery refuses before creating a destination, and `test_recovered_first_stage_rejects_source_later_stage_orphan_intent` verifies a recovered run fails closed if that source evidence later diverges.
- Focused runner and skill tests after the review fix: `pytest tests/test_batch_skill.py tests/test_editorial_batch_runner.py -q` → **301 passed**.
- Full suite in the isolated branch worktree with minimal synthetic `content/published/` placeholders (no source post text copied): `pytest -q` → **870 passed**; the temporary fixtures were removed after the run.
- Before the review fix, the clean worktree without local fixtures reported **866 passed, 2 failed** because two content/scheduling tests require ignored published-file paths. The original checkout's full suite at that checkpoint reported **873 passed**. The scoped runner/skill files were byte-identical across worktrees.
- `git diff --check` passed in the isolated worktree.
