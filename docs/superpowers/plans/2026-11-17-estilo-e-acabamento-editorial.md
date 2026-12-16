# Editorial Style and Finish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a non-blocking style diagnostic to the project's canonical writing guide.

**Architecture:** Put all four style checks in `docs/guia-escrita.md`, the existing single source of editorial rules. Keep the check advisory, preserve author voice, and leave existing skills and pipeline stages unchanged.

**Tech Stack:** Markdown documentation; shell-based content verification.

## Global Constraints

- The check is diagnostic and creates no gate, minimum score, retry, or automatic block.
- Keep `docs/guia-escrita.md` as the single source of editorial rules.
- Preserve facts, thesis, central structure, context, evidence, and deliberate authorial voice.
- Do not revise or modify already published posts.
- Do not alter stages, checkpoints, topic selection, length rules, factual criteria, or human approval.

---

### Task 1: Add the style diagnostic to the canonical guide

**Files:**
- Modify: `docs/guia-escrita.md` (add a subsection after §8, before the historical review adjustments in §9)

**Interfaces:**
- Consumes: the approved design in `docs/superpowers/specs/2026-11-17-estilo-e-acabamento-editorial-design.md`
- Produces: a concise editorial diagnostic covering one primary ending, functional contrasts, less explanatory transitions, and preserved author voice

- [ ] **Step 1: Add the subsection**

Add `## 8b. Coerência e acabamento de estilo` after §8. State that reviewers should:

1. Prefer one primary ending; remove competing endings that repeat the thesis.
2. Keep substantive contrasts and review repetitive opposition used only for emphasis.
3. Review transitions that announce or summarize an idea without advancing it.
4. Preserve deliberate authorial vocabulary, cadence, opinions, and structure.

State explicitly that these are diagnostic suggestions, not a gate or requirement to change every draft; comments should cite the passage and suggest a proportionate edit. Preserve the author-material rule to retain thesis and order by default.

- [ ] **Step 2: Verify the guide and scope**

Run:

```bash
rg -n -A18 '^## 8b\\. Coerência e acabamento de estilo' docs/guia-escrita.md
git diff --check -- docs/guia-escrita.md
git diff -- docs/guia-escrita.md
```

Expected: the new subsection contains all four checks and says the check is non-blocking; `git diff --check` reports no whitespace errors; the diff touches only `docs/guia-escrita.md`.

- [ ] **Step 3: Commit only the guide**

```bash
git add docs/guia-escrita.md
git commit -m "docs: add editorial style finish checks"
```

Expected: one documentation commit containing only `docs/guia-escrita.md`; unrelated pre-existing workspace changes remain unstaged and untouched.
