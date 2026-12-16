# Ignore Archived Topics in Scheduling Inventory Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Allow scheduling inventory scans to resolve active posts when unrelated archived topics retain `draft_file` paths under `content/arquived/`.

**Architecture:** Keep archived artifacts and topic YAML unchanged. In the shared draft-to-topic resolver, skip archived topic records before validating their `draft_file`; active topic mappings remain strict. Add a regression test at the resolver seam and verify the real scheduling gates.

**Tech Stack:** Python, pytest, PyYAML.

## Global Constraints

- Do not alter archived topic records or move archived posts.
- Do not weaken validation for active topics or unlinked drafts.
- Do not modify the LinkedIn draft or schedule anything until the registry checks pass and a valid slot is selected.

---

### Task 1: Reproduce and fix archived-topic resolution

**Files:**
- Modify: `tests/test_topic_artifacts.py`
- Modify: `topic_artifacts.py`

**Interfaces:**
- Consumes: `resolve_topic_id_for_inventory(post_path, topics_dir=..., root=...)`
- Produces: resolution of active scheduled posts unaffected by unrelated topics with `status: archived`.

- [x] Add a test with one existing published post mapped to an active topic and a separate archived topic whose `draft_file` points into `content/arquived/`.
- [x] Run that test and confirm it fails specifically because the archived topic path is rejected.
- [x] In `resolve_topic_for_draft`, skip records with `status == "archived"` before examining their `draft_file`.
- [x] Re-run the regression test and the focused topic-artifact and scheduling tests.

### Task 2: Verify scheduling gates

**Files:**
- No further source changes expected.

**Interfaces:**
- Consumes: repository schedule markers and topic metadata.
- Produces: valid slot inventory and a clean `scheduling_registry.py --check`.

- [x] Run `python3 scheduling_slots.py --from 2026-11-19 --to 2026-12-04 --clusters`.
- [x] Run `python3 scheduling_registry.py --check`.
- [x] If either gate still fails, stop without changing archived data or attempting browser actions.
