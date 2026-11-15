# Editorial Material Entry Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a canonical Block 2 path for researching and developing either a complete author-provided draft or a partial consultation, without disrupting the backlog-driven batch.

**Architecture:** Keep the existing `ready_for_research` batch and its checkpoints unchanged. Add a distinct author-material mode with two explicit intents: `draft` performs evidence research and revision while preserving author structure; `consultation` returns a sourced answer only and changes no draft unless incorporation is explicitly requested. Update the editorial guide first, then align entry-point, research and QA documentation.

**Tech Stack:** Markdown contracts and repository documentation; existing `last30days` and web research tools; no code or runtime dependencies.

## Global Constraints

- Preserve the strict boundary between Block 1, Block 2, QA, and publication.
- Never invent facts; factual claims in a developed draft must be traceable to title, URL and date.
- Keep author headings, topic order and thesis unless the author explicitly asks for restructuring.
- A partial consultation does not rewrite or alter a draft unless the author asks to incorporate the answer.
- A reviewed integral draft is returned in conversation by default, outside the pipeline; save to `content/drafts/` only on explicit author request, without creating a topic or recognized topic status.
- The author-material stage ends after critique, revalidation and humanization in editorial state `drafted`; it invites later human QA without invoking it automatically.
- A saved author-material draft without recognized flow state may receive textual review, but cannot be approved, published or scheduled until that state exists; QA must not invent a topic or topic status.
- Human QA remains the only authority for `approved`; this path never publishes or schedules.

---

### Task 1: Define the author-material contract in the writing guide

**Files:**
- Modify: `docs/guia-escrita.md`

**Interfaces:**
- Produces the canonical rules for the two author-material intents, source quality, uncertainty labels, structure preservation, and consultation-to-draft incorporation.

- [x] Add a section distinguishing `rascunho integral` from `consulta parcial`.
- [x] Specify that integral-draft research checks claims, seeks primary and independent sources when available, and adds relevant context without deleting existing headings or changing the thesis silently.
- [x] Specify that consultation returns a concise answer with evidence and uncertainty, and is non-mutating unless incorporation is explicitly requested.
- [x] Specify that developed posts retain a `## Fontes` list of actually used sources and clearly mark unsupported claims for author decision.
- [x] Review neighboring format, source and QA rules for contradictions.
- [x] Harmonize evidence and source rules: topic drafts trace facts and `## Fontes` to the brief; author-material drafts trace factual claims and cited sources to the `develop-author-material` evidence record, with title, URL and date and no requirement for a nonexistent brief. Flag evidence gaps, contradictions and uncertainties to the author.

### Task 2: Add the canonical Block 2 intake branch

**Files:**
- Modify: `AGENTS.md`
- Add: `.agents/skills/develop-author-material/SKILL.md`

**Interfaces:**
- Consumes the approved author-material contract from Task 1.
- Produces the canonical invocation and transition rules for author-provided material.

- [x] Keep `run-editorial-batch` unchanged as the entry point for backlog batches.
- [x] Document a separate author-material branch that accepts either an integral draft or a partial consultation, without pretending either is a backlog topic.
- [x] For integral drafts, prescribe `research → fact/evidence ledger → revise preserving headings → critique/revalidate → humanize passes → return drafted response in conversation`; invite later human QA without invoking it automatically, and persist only when explicitly requested.
- [x] For consultations, prescribe `research → sourced answer`; stop without draft edits unless explicit incorporation is requested.
- [x] State that explicit incorporation returns to the integral-draft branch and then goes through the standard review gates.
- [x] Preserve all current no-publication, no-auto-approval, checkpoint and batch-selection behavior.

### Task 3: Align skill discovery and QA guidance

**Files:**
- Modify: `mapa.md`
- Modify: `.agents/skills/qa-draft/SKILL.md`
- Modify: `.agents/skills/research-topic/SKILL.md`

**Interfaces:**
- Consumes the intake branch from Task 2 and the canonical rules from Task 1.
- Produces consistent invocation cues, research sourcing expectations and QA handling.

- [x] Update `mapa.md` with when to use the author-material path for a full draft versus a narrow factual question.
- [x] Clarify in research guidance that author-provided material is a separate valid research input, not a fabricated `ready_for_research` topic.
- [x] Clarify QA modification flow: preserve structure by default, re-check updated facts/sources, rerun required reviews, and leave the draft `drafted` pending human approval; author-saved drafts without recognized topic state cannot be approved or published and must not gain an invented topic/status.
- [x] Avoid duplicating the writing guide's editorial/source rules in skills; reference the guide.

### Task 4: Validate the documentation contract

**Files:**
- Validate: `AGENTS.md`, `docs/guia-escrita.md`, `.agents/skills/develop-author-material/SKILL.md`, `.agents/skills/research-topic/SKILL.md`, `.agents/skills/qa-draft/SKILL.md`, `mapa.md`; verify `.agents/skills/run-editorial-batch/SKILL.md` remains unchanged by this task.

**Interfaces:**
- Checks all docs agree on entry point, branch outcomes, structure preservation, research traceability, approval and publication boundaries.

- [x] Search the edited documents for conflicting statements about the only Block 2 entry, research eligibility, headings, draft mutation, and approval.
- [x] Verify the backlog batch sequence is unchanged and the consultation path ends without editing unless incorporation is explicit.
- [x] Review `git diff` for scope and confirm only intended documentation changed.
- [x] Harmonize `AGENTS.md` persistence rules: distinguish the topic-batch persistent outputs from author-material's conversational defaults, including Modo A save-on-request, Modo B no persistence, and explicit consultation incorporation via Modo A; validate that `run-editorial-batch` remains unchanged.
