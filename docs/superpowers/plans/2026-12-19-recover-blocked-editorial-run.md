# Recover Blocked Editorial Run Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add an explicit, auditable way to create a new run from a terminally blocked stage while preserving the original run and its approved prefix.

**Architecture:** Add a runner-owned `recover_blocked_run(...)` operation. It validates the blocked source run, copies only its approved canonical prefix into a new run with verifiable lineage, and starts at the source run's blocked stage. The old run and global `hard_failure` semantics remain unchanged.

**Tech Stack:** Python 3, PyYAML, pytest, existing `editorial_batch` and `editorial_batch_runner` persistence contracts.

**Spec:** `docs/superpowers/specs/2026-12-19-recover-blocked-editorial-run-design.md`

## Global Constraints

- Preserve the original blocked run and all its files byte-for-byte.
- Do not edit run journals, state, events, reviews, or manifests outside the runner.
- Recovery requires explicit human confirmation and a non-empty reason.
- `hard_failures` remain terminal in the original and recovery runs.
- Import only the approved canonical stage prefix; resume at the blocked stage.
- A recovered draft still passes all canonical stages and ends at `drafted`; never mark `approved` or publish.
- Any corrupt, divergent, incomplete, or symlinked source evidence fails closed without creating a destination run.

## Review Focus

- **Corrupt or symlinked source evidence:** recovery rejects it and leaves source and destination unchanged. Test in Task 1.
- **A blocked stage without an approved canonical prefix:** recovery rejects it rather than skipping required stages. Test in Task 1.
- **Topic YAML status or artifact bytes diverge from the latest approved source checkpoint:** recovery rejects it without changing topic status. Test in Task 1.
- **Destination run already exists or confirmation/reason is missing:** reject without overwriting or partial creation. Test in Task 1.
- **A valid recovery must start at exactly the blocked stage and preserve source lineage:** verify with a runner integration test in Task 2.

---

### Task 1: Canonical recovery snapshot and persistence

**Files:**
- Modify: `editorial_batch.py`
- Test: `tests/test_editorial_batch_runner.py`

**Interfaces:**
- Produces this recovery persistence helper consumed by `editorial_batch_runner.recover_blocked_run`:

```python
freeze_recovered_run(
    runs_dir, new_run_id, source_run_id, topic_id, reason,
    source_manifest, source_state, source_events, blocked_stage, *, confirm
) -> dict
```

- A recovery manifest records `recovered_from`, topic, blocked stage, reason, explicit authorization, and each inherited stage's source event ID plus source result/review paths and fingerprints.
- Imported stage evidence is written under the destination run's canonical result/review paths. The destination state contains the imported canonical prefix and its latest approved checkpoint; the frozen queue starts `running` at the blocked stage.

- [ ] **Step 1: Write failing persistence-contract tests**

Add tests proving the helper creates a recovery manifest, imported canonical evidence, and a checkpoint whose `completed_stages` are exactly the source run's approved prefix. Assert the recovery metadata identifies the source run and blocked stage.

Add rejection tests for corrupt evidence, a missing or non-approved prior stage, source artifact fingerprint mismatch, invalid source identity, and an occupied destination. For every rejection, compare source and destination bytes before and after; the source must remain unchanged and no partial destination may remain.

- [ ] **Step 2: Run the focused tests and verify they fail for the missing recovery contract**

Run: `pytest tests/test_editorial_batch_runner.py -q`
Expected: the new recovery tests fail because the recovery persistence helper is not implemented.

- [ ] **Step 3: Implement `freeze_recovered_run(...)`**

In `editorial_batch.py`, implement the signature above. Require `confirm is True`. Build the destination run in a staging directory, remap imported results/reviews to canonical destination paths and idempotency keys, record lineage/fingerprints, and atomically install the completed destination. Reuse `_load_manifest`, `_valid_commit_event`, `_queue_fingerprint`, `_atomic_write`, and existing path validation rather than weakening them.

- [ ] **Step 4: Run the focused tests and verify they pass**

Run: `pytest tests/test_editorial_batch_runner.py -q`
Expected: all recovery-contract tests pass; source bytes are unchanged on success and failure.

---

### Task 2: Runner recovery command, validation, and operational contract

**Files:**
- Modify: `editorial_batch_runner.py`
- Modify: `tests/test_editorial_batch_runner.py`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Modify: `AGENTS.md`

**Interfaces:**
- Public API:

```python
recover_blocked_run(
    workspace_root, runs_dir, source_run_id, topic_id, new_run_id, reason,
    *, confirm, topics_dir=None
) -> dict
```

- CLI:

```sh
python3 -m editorial_batch_runner recover \
  --source-run-id SOURCE_RUN \
  --topic-id TOPIC_ID \
  --run-id NEW_RUN \
  --reason "..." \
  --confirm
```

- On success, `next --run-id NEW_RUN` returns the source run's blocked stage at cycle 1. The original run remains blocked and unchanged.

- [ ] **Step 1: Write failing runner/API and CLI tests**

Test that a valid recovery returns a new run linked to the source, starts at the blocked stage, retains the approved prefix, and leaves source files and topic YAML unchanged. Test rejection when `confirm` is false, reason is blank, topic/status does not match the approved checkpoint, the source stage is not terminally blocked, the source prefix has an unapproved review, or the destination exists.

Add an integration test that submits a corrected artifact to the recovered run with an editorial `required_fix` and no `hard_failures`; assert the runner returns `retry` rather than `blocked`. Also assert that a real `hard_failure` in the recovered run remains terminal.

- [ ] **Step 2: Run the focused tests and verify they fail for the missing API/command**

Run: `pytest tests/test_editorial_batch_runner.py -q`
Expected: new tests fail because `recover_blocked_run` and the `recover` CLI command do not exist.

- [ ] **Step 3: Implement runner orchestration**

Add `recover_blocked_run` to `editorial_batch_runner.py`. Validate the full source via `_snapshot`; require source `status == "blocked"`, an approved canonical prefix, the blocked stage immediately following that prefix, current topic status consistent with the last approved transition, and a source state with no pending intent. Require `confirm is True` and a non-empty reason. Delegate destination persistence to the Task 1 helper.

Extend `_load_manifest`, `_snapshot`, `_validate_event_envelope`, `_topic_status_plan`, and `next_action` only as needed to validate imported canonical evidence and resume at the recovery stage. Do not alter `gauntlet_loop._classify_cycle` or retry/block semantics.

Expose the API through the `recover` CLI subcommand with the exact flags above. Validation errors must leave the source and destination unchanged.

- [ ] **Step 4: Document the narrow recovery exception**

Update `.agents/skills/run-editorial-batch/SKILL.md` and `AGENTS.md` to state that ordinary blocked topics remain terminal, and only the runner's explicit, human-confirmed recovery operation may create a lineage-linked new run. Document the required source validations, immutable original run, and that all normal gates still apply.

- [ ] **Step 5: Run focused and full verification**

Run: `pytest tests/test_editorial_batch_runner.py -q`
Expected: all focused runner tests pass.

Run: `pytest -q`
Expected: the complete suite passes with no regressions.

- [ ] **Step 6: Review the diff and commit only the implementation files**

Review `git diff --check` and the exact changed-file list. Do not include existing user changes, the current blocked run, or the current topic YAML in the commit. Commit only after explicit authorization to implement and commit.
