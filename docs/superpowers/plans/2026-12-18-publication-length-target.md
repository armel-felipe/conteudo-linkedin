# Publication Length Target Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Align active editorial instructions on a 2,750–3,000-character target band without imposing a minimum or weakening the absolute 3,000-character cap.

**Architecture:** Keep `docs/guia-escrita.md` as the sole source of writing rules. Update active summaries and executor/reviewer contracts to point to the same flexible target, update contract tests, and leave historical plans/specs unchanged.

**Tech Stack:** Markdown, YAML/agent instruction files, pytest.

**Spec:** `docs/superpowers/specs/2026-12-18-publication-length-target-design.md`

## Global Constraints

- Count publication text only; exclude the internal sources block.
- 2,750–3,000 characters is a target, never a minimum, gate, or reason to inflate.
- 3,000 characters remains the absolute publication-text ceiling.
- Develop the complete argument first; preserve context, evidence, and central ideas.
- Preserve historical plans/specs and do not change pipeline stages or gates.

## Review Focus

- Below-target complete drafts remain valid and are not expanded artificially.
- Source-block characters do not count toward the target or cap.
- Existing full-context-before-condensation and no-silent-cut rules remain intact.
- Active reviewers do not treat the target as a gate or ask for padding.
- Old ranges in historical documents remain untouched and clearly historical.

---

### Task 1: Align the writing source and active operational contracts

**Files:**
- Modify: `docs/guia-escrita.md`
- Modify: `AGENTS.md`, `README.md`, `mapa.md`, `docs/fluxo-operacao.md`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`
- Modify: `.agents/skills/write-post/SKILL.md`
- Modify: `.agents/skills/develop-author-material/SKILL.md`
- Modify: `.agents/agents/li-human-pt-revisor/AGENT.md`
- Modify: `.agents/agents/li-human-pt-executor/AGENT.md`
- Modify: `.agents/agents/escrita-revisor/AGENT.md`
- Modify: `.agents/agents/escrita-executor/AGENT.md`

- [x] Update the guide’s preferred band from 1,800–2,500 to 2,750–3,000 characters; state explicitly that 2,750 is not a minimum, padding is prohibited, and the 3,000-character text cap excludes internal sources.
- [x] Align each active summary/contract to that wording while preserving full-context-first, evidence/context retention, and two-options-if-central-cut rules.
- [x] Keep archived plans and historical specs unchanged.

### Task 2: Update contract tests and verify consistency

**Files:**
- Modify: `tests/test_editorial_quality_contract.py`
- Test: `tests/test_editorial_quality_contract.py`

- [x] Update assertions that encode the old preferred band to require the new target, non-minimum behavior, and unchanged absolute cap.
- [x] Run `python3 -m pytest tests/test_editorial_quality_contract.py`.
- [x] Search active instruction files for the old preferred band and inspect every remaining hit; confirm all remaining hits are historical or unrelated.
- [x] Run the full test suite if the targeted contract test passes.
