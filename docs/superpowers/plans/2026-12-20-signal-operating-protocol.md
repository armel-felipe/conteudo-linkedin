# Signal Operating Protocol Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make project-level instructions require scoped, evidence-based progress when the author asks to work on a signal.

**Architecture:** Add a concise operational subsection to the root `AGENTS.md`. Preserve existing block boundaries and gates; clarify how to scope single-signal work and how to report a real blocker.

**Tech Stack:** Markdown documentation only.

**Spec:** `docs/superpowers/specs/2026-12-20-pipeline-signal-operating-protocol-design.md`

## Global Constraints

- Do not relax novelty or diversity gates.
- Do not cross pipeline block boundaries or auto-approve/publish.
- A one-signal scope may compare relevant signals and historical topics, but must not trigger full-batch processing.
- Do not call a topic duplicate based on topical overlap alone.
- Regenerate the operational panel after persistent changes to pipeline artifacts, not for an instruction-only edit.

## Review Focus

- Ambiguous requests: infer the next useful in-scope gate from project rules and ask only if the answer changes the work.
- Single-signal scope: compare related evidence/history without processing the whole discovered batch.
- Novelty versus diversity: keep both tests explicit and separate.
- Blocked progression: state the exact failed gate/evidence instead of handing the next step back to the author.
- Pipeline boundaries: do not imply that a topic is promoted, approved, or published unless its gates and human decisions say so.

---

### Task 1: Add the signal-request protocol to the project contract

**Files:**
- Modify: `AGENTS.md`

- [ ] **Step 1: Add a subsection under “Regras dos blocos” or “Regras centrais”** with the five behaviors specified by the design: identify requested outcome, advance to the next useful in-scope gate, honor single-signal scope while comparing relevant history, separate overlap/novelty/diversity, and explain concrete blockers without assigning agent-doable work back to the author.
- [ ] **Step 2: Check the contract for contradictions** with block boundaries, novelty/diversity fail-closed rules, batch requirements, and panel regeneration requirements; keep existing stronger constraints authoritative.
- [ ] **Step 3: Verify the documentation diff** with `git diff --check` and inspect the `AGENTS.md` diff to ensure only the intended subsection was added.

**Expected result:** A project-local rule that steers future signal requests toward useful, scoped progression without weakening pipeline gates.
