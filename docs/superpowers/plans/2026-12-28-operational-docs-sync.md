# Operational Documentation Sync Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Align the active operational docs with the tested signal-scoped, retry, and recovery behavior, then publish only the related implementation and documentation changes on a focused Git branch.

**Architecture:** Keep the runner skill as the detailed operator procedure and align the central project contract and flow overview with it. Preserve historical documentation and unrelated dirty work; commit the runner fix and its tests with the docs that describe those changes.

**Tech Stack:** Markdown, Python 3, pytest, YAML, Git

**Spec:** `docs/superpowers/specs/2026-12-28-operational-docs-sync-design.md`

## Global Constraints

- The runner remains the only writer of manifests, states, events, and Gauntlet journals.
- `review_retry` is non-mutating; the artifact and original payload stay unchanged, and only one fresh review is allowed.
- Explicit `hard_failures` cannot be replaced by an approval; divergent persistence evidence fails closed.
- Recovery creates a new lineage-linked run only after explicit confirmation; the original blocked run remains unchanged.
- Signal-scoped requests do not implicitly start a batch or create a post.
- The batch ends at `drafted`; approval and publication remain separate human-authorized stages.
- Historical specs/plans, dashboard and scheduling work, and research/content artifacts are outside this commit.

## Review Focus

- A malformed review with no explicit hard failure gets only the bounded retry path; pin with `test_review_retry_classification_follows_hard_failure_and_preflight`.
- A review containing an explicit hard failure remains terminal even if another review field is malformed; pin with the same parametrized runner test and its `hard_failure` case.
- Invalid action, artifact, journal, or orphan evidence blocks before retry classification; pin with the runner preflight cases in `tests/test_editorial_batch_runner.py`.
- A first-stage recovery with an unsafe parent symlink is rejected; pin with `test_recovered_first_stage_rejects_symlinked_source_state_parent`.
- A first-stage recovery rejects unmatched source-topic intents for later stages both before destination creation and when validating an already recovered run; pin with `test_recover_first_stage_rejects_later_stage_orphan_intent` and `test_recovered_first_stage_rejects_source_later_stage_orphan_intent`.
- A signal-specific request must not be treated as batch authorization; verify this boundary by reading the active docs back together in Task 1.

---

### Task 1: Align active operational contracts

**Files:**
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Modify: `AGENTS.md`
- Modify: `docs/fluxo-operacao.md`

**Interfaces:**
- The runner skill remains the detailed procedure for `review_retry`, `review_block`, preflight, temporary-payload handling, and explicit recovery.
- `AGENTS.md` remains the project-wide authority for signal-request precedence and block boundaries.
- `docs/fluxo-operacao.md` summarizes the same behavior for operators without duplicating implementation details.

- [x] **Step 1: Document bounded review retry and non-retryable hard failures**
  - State the read-only preflight boundary, same run/topic/stage/cycle, unchanged artifact/payload, one fresh reviewer, and stop/block behavior after a second invalid review or reviewer unavailability.
  - State that `review_block` preserves explicit hard-failure reasons and must not be replaced by another review.
- [x] **Step 2: Document explicit recovery and source-run immutability**
  - State that recovery requires explicit confirmation and creates a new lineage-linked run.
  - State that first-stage recovery is accepted only with validated lineage/state evidence and that path symlinks/divergence fail closed.
- [x] **Step 3: Make the signal boundary explicit in the flow overview**
  - Keep isolated signal analysis/reaction separate from `run-editorial-batch`.
  - State that an existing checkpoint is not authorization to resume a batch.
- [x] **Step 4: Read the three active docs back and check for contradictory instructions**

### Task 2: Record final implementation evidence

**Files:**
- Modify: `docs/superpowers/plans/2026-12-28-editorial-review-recovery.md`

- [x] **Step 1: Record the follow-up fixes for oversized JSON numbers and symlinked source-state parent components**
- [x] **Step 2: Record the current complete test result and clean diff check**

### Task 3: Verify the scoped change set

**Files:**
- No source changes unless a test identifies a documentation or behavior mismatch.

- [x] **Step 1: Run the focused skill and runner tests**
  - Run: `pytest tests/test_batch_skill.py tests/test_editorial_batch_runner.py -q`
- [x] **Step 2: Run the complete suite**
  - Run: `pytest -q`
  - Expected: all tests pass in the checkout with local fixtures; the clean worktree is missing two ignored content fixtures, so its two environment-dependent failures are recorded in the implementation plan.
- [x] **Step 3: Run `git diff --check` and review the exact staged-file allowlist**
  - Confirm unrelated dashboard, scheduling, signal-research, draft, brief, generated-panel, and temporary files are not staged.

### Task 4: Commit and synchronize the allowlisted work

**Files:**
- Stage only: `AGENTS.md`
- Stage only: `.agents/skills/run-editorial-batch/SKILL.md`
- Stage only: `docs/fluxo-operacao.md`
- Stage only: `docs/superpowers/specs/2026-12-28-operational-docs-sync-design.md`
- Stage only: `docs/superpowers/plans/2026-12-28-operational-docs-sync.md`
- Stage only: `docs/superpowers/plans/2026-12-28-editorial-review-recovery.md`
- Stage only: `editorial_batch_runner.py`
- Stage only: `gauntlet_loop.py`
- Stage only: `tests/test_editorial_batch_runner.py`
- Stage only: `tests/test_batch_skill.py`

- [x] **Step 1: Create a focused docs branch from the current `main` HEAD**
- [x] **Step 2: Stage only the explicit allowlist and inspect the staged diff**
- [x] **Step 3: Commit with a conventional `fix(editorial): ...` message**
- [x] **Step 4: Push the branch to `origin` and verify the pushed commit SHA**
- [x] **Step 5: Confirm all unrelated work remains present and unstaged**

### Review follow-up (2026-12-28)

- The whole-branch review found that recovery filtered source intents only by the blocked stage. The runner now rejects unmatched intents for any stage of the source topic while preserving intents paired with canonical commits.
- Both regression tests were observed failing before the validator changes and passing after them.
- Post-fix verification: focused runner/skill tests **301 passed**; full branch suite **870 passed** with temporary synthetic published-file placeholders, all removed; `git diff --check` passed.
- The reviewer’s CLI-enforcement question was left as an explicit operator-procedure boundary: the one-review limit remains in the batch skill; `review_retry` stays non-mutating.
