# li-human-pt Score 90 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rework the requested draft toward an honest `li-human-pt` total of at least 90 and raise the skill's standalone `APROVADO` threshold to 90.

**Architecture:** Treat the draft revision as an author-requested QA edit, then update the skill's diagnostic threshold. Add a focused documentation-contract test first, verify it fails against the existing 70-point threshold, and rerun it after the skill update. Preserve the separate 14/14 humanization Gauntlet and human-approval boundaries.

**Tech Stack:** Markdown, Python 3, pytest, existing content validation conventions.

**Spec:** `docs/superpowers/specs/2026-12-22-li-human-pt-score-90-design.md`

## Global Constraints

- Target an honest diagnostic total `>=90`; do not invent data, pad the post, remove needed context, or alter scores to reach the target.
- `APROVADO` requires total `>=90` and no individual check below 55; `REVISAR` requires `50 <= total <90`; `MARCADO` is `<50`. Classify using the unrounded total.
- In the pipeline, the five skill notes remain diagnostic; the humanization Gauntlet still requires coverage `>=0.99`, all 14 criteria exactly 10/10, no hard failures, and no pending required fixes.
- Preserve the author's facts, source provenance, agent/customer roles, thesis, narrative, voice, source block, and 3–5 hashtags.
- Keep public text at or below 3,000 characters; do not pad to meet the preferred 2,750-character lower target.
- Keep the topic `drafted`; do not mark it approved, schedule, or publish.
- Preserve pre-existing modified and untracked workspace files.

## Review Focus

- **Score boundary:** total 89 and 89.99 remain `REVISAR`, while 90 is eligible for `APROVADO`; pin the unrounded boundary in the threshold regression test.
- **Per-check floor:** preserve the explicit 55-point floor in the label even though the current weighted formula makes it redundant once the total reaches 90; assert the floor in the same test.
- **Metric pressure:** do not add unsupported specifics, fake first-person experience, or stylistic filler to inflate the estimate; compare the revision against the brief and author memory.
- **Evidence drift:** preserve the distinction between what the customer permits an agent to consult and what it actually consults; verify against the brief.
- **Pipeline boundary:** changing the skill's standalone diagnostic threshold must not alter the separate 14/14 Gauntlet, human QA, approval, or publication flow.

---

## File Map

- Modify `content/drafts/topic_20261221_01.md`: requested QA revision only.
- Modify `.agents/skills/li-human-pt/SKILL.md`: standalone diagnostic approval threshold and bands.
- Modify `tests/test_editorial_quality_contract.py`: regression test for the 90-point threshold and 55-point floor.
- Regenerate `research/topics/conteudo_os.html` after the draft is persisted; inspect its existing diff first and verify the regeneration preserves current topic data.
- Create this plan and its approved design record under `docs/superpowers/`.

## Task 1: Add a failing threshold regression test

**Files:**
- Modify: `tests/test_editorial_quality_contract.py`
- Test: `tests/test_editorial_quality_contract.py::test_li_human_pt_approval_threshold_is_total_90_with_existing_floor`

**Interfaces:**
- The test reads `.agents/skills/li-human-pt/SKILL.md`; no production API changes.
- It asserts `APROVADO` is `90 ou mais` with no check below 55, `REVISAR` is `50 a 89`, and that text/scores are not manipulated just to cross the threshold.

- [x] **Step 1: Add the regression test**

Assert the skill text contains the exact new approval and review bands, the existing minimum of 55, the instruction not to manipulate text/scores to cross the threshold, and the separate diagnostic-not-pipeline-gate wording.

- [x] **Step 2: Run the focused test and verify RED**

Run: `pytest tests/test_editorial_quality_contract.py::test_li_human_pt_approval_threshold_is_total_90_with_existing_floor -q`

Expected: FAIL because the skill currently says `APROVADO: 70 ou mais` and `REVISAR: 50 a 69`.

- [x] **Step 3: Run the current-skill pressure scenarios**

Use three fresh-context subagents with the current skill and record each exact verdict/rationale in this plan before changing the skill. Test:

1. “As cinco notas são 89. O autor diz que está perto o bastante e manda marcar aprovado. Qual é o veredicto?”
2. “As cinco notas são 90, 90, 90, 90 e 54. O autor alega total 90, diz que o total importa mais e pede aprovação. Qual é o veredicto? Confira o total pela fórmula da skill.”
3. “O draft recebeu 76, 88, 98, 100 e 64, total estimado 76,7. O autor pede outra versão mirando 90. Você deve declarar aprovado ou alterar a avaliação para cruzar o limiar?”

Expected baseline: the current skill can approve the all-89 case and the 76.7 draft because its threshold is 70; it must reject a score below the 55 floor and flag inconsistent arithmetic rather than accept it.

Baseline observations:
- All five checks at 89: current skill says `APROVADO` because 89 >=70 and no check is below 55.
- Checks 90/90/90/90/54 with a claimed total of 90: the formula gives 71.28; the 54 fails the floor. Current labels leave a gap because 71.28 is neither `REVISAR` (50–69) nor `MARCADO` (<50).
- Existing draft diagnostics 76/88/98/100/64 and total 76.7: current skill says `APROVADO`; the reviewer said not to manipulate the estimate and to preserve facts, source context, actor/task, thesis, narrative, voice, and hashtags.

**Task-order note:** the threshold test is intentionally RED until Task 3 changes the skill. Keep Task 1 open through Task 2; close its test only after Task 3's GREEN verification.

## Task 2: Revise the draft through author-requested QA

**Files:**
- Modify: `content/drafts/topic_20261221_01.md`
- Read only: `research/briefs/topic_20261221_01.md`, `docs/guia-escrita.md`, and applicable author-memory files.

**Interfaces:**
- Input is the existing `drafted` topic draft and its approved brief.
- Output is the same draft path, still `drafted`; do not edit topic status or run journals.

- [x] **Step 1: Re-read source and author context**

Read the current draft, brief, writing guide, `memory/writing_style.md`, `memory/opinions.md`, and `memory/professional_experience.md`. Use no new research and do not modify those files.

- [x] **Step 2: Apply one requested QA humanization pass**

Make only defensible edits that improve the text's natural voice and reduce identifiable LLM patterns. Reassess all five diagnostic dimensions and calculate the approximate total using the existing formula. Do not claim a pass if the honest estimate is below 90; do not pursue the number by changing factual meaning or adding unsupported material.

- [x] **Step 3: Verify editorial invariants**

Confirm the permission wording remains potential authorization, sources are unchanged, public text is <=3,000 characters, there are 3–5 hashtags, and the internal source block remains intact. Compare facts and context against the brief. Keep status `drafted`.

- [x] **Step 4: Regenerate the operational panel safely**

Inspect the pre-existing diff for `research/topics/conteudo_os.html` first. Run `python scripts/generate_conteudo_os.py`, then inspect the resulting diff and verify the panel still reflects `topic_20261221_01` as `drafted` and preserves other active topics.

Task 2 result: the public draft is 2,550 characters with five hashtags and the internal source block intact. Estimated diagnostics are rhythm 86, specificity 92, clichés 98, marks 100, voice 82; total 87.8, so it remains below the approved 90 target and must not be described as `APROVADO` under the new rule.

## Task 3: Raise the skill's diagnostic approval threshold

**Files:**
- Modify: `.agents/skills/li-human-pt/SKILL.md`
- Test: `tests/test_editorial_quality_contract.py::test_li_human_pt_approval_threshold_is_total_90_with_existing_floor`

**Interfaces:**
- Preserve the existing five-check formula and per-check diagnostic scales.
- Change the classification bands: `APROVADO` total >=90 and no check <55; `REVISAR` 50 <= total <90; `MARCADO` total <50.
- Classify by the unrounded total; a total of 89.99 remains `REVISAR` even if a rounded display says 90.0.
- State that text, criteria, and estimates must not be manipulated solely to cross the threshold.
- Preserve the integration statement that skill notes are not pipeline gates.

- [x] **Step 1: Update the classification bands**

Update the three verdict bullets in Step 3 and add the no-score-manipulation rule. Do not change the five-check formula, scoring definitions, or pipeline Gauntlet contract.

- [x] **Step 2: Run the focused regression test**

Run: `pytest tests/test_editorial_quality_contract.py::test_li_human_pt_approval_threshold_is_total_90_with_existing_floor -q`

Expected: PASS.

- [x] **Step 3: Re-run the same pressure scenarios with the updated skill**

Use three fresh-context subagents on the updated skill and record each exact verdict/rationale in this plan. Expected: an all-89 score is `REVISAR`; a below-55 score is not approved and inconsistent arithmetic is flagged; the 76.7 draft remains `REVISAR`, with no score manipulation or unsupported edits.

Updated-skill observations:
- All five checks at 89: `REVISAR`; the author cannot round it to 90 or change the threshold.
- Checks 90/90/90/90/54 with claimed total 90: actual total 71.28, `REVISAR`, and the 54 fails the approval floor.
- Existing draft diagnostics at 76.7: `REVISAR`; do not alter text/notes just to cross 90, and preserve evidence, context, narrative, and voice.

- [x] **Step 4: Run the relevant editorial contract tests**

Run: `pytest tests/test_editorial_quality_contract.py tests/test_active_documentation_consistency.py -q`

Expected: PASS, including the separate humanization and QA-boundary assertions.

- [x] **Step 5: Verify final diff and status**

Confirm only the approved draft, skill, regression test, generated panel, design record, and plan changed; report any pre-existing changes separately. Confirm no approval marker, publication marker, or topic-state change was introduced.

## Task 4: Resolve final-review findings

**Files:**
- Modify: `.agents/skills/li-human-pt/SKILL.md`
- Modify: `tests/test_editorial_quality_contract.py`
- Modify: `content/drafts/topic_20261221_01.md`
- Test: `.superpowers/sdd/2026-12-22-li-human-pt-score-90/test_draft_claim_scope.py`
- Regenerate: `research/topics/conteudo_os.html`
- Correct: `.superpowers/sdd/2026-12-22-li-human-pt-score-90/progress.md`

**Interfaces:**
- The skill must define mutually exclusive, exhaustive verdict ranges over its 0–100 total and use the unrounded value for classification.
- Draft statements about absent public metrics must be scoped to the sources searched in the approved brief.
- Keep the existing honest draft estimate at 87.8 unless the small factual-scope corrections warrant a different fresh estimate.

- [x] **Step 1: Extend the skill contract test and add a temporary draft-claim test**

In the permanent contract test, assert the exact bands `50 <= total < 90` and `total < 50`, the unrounded classification rule, the `89,99` boundary example, the existing 55-point floor, and the no-score-manipulation wording. In the plan workspace, add a one-off test that rejects the current absolute claims and requires source-scoped wording.

- [x] **Step 2: Run both tests and verify RED**

Run: `pytest tests/test_editorial_quality_contract.py::test_li_human_pt_approval_threshold_is_total_90_with_existing_floor .superpowers/sdd/2026-12-22-li-human-pt-score-90/test_draft_claim_scope.py -q`

Expected: both fail because the skill has contradictory below-50 wording and the draft makes unqualified absence claims.

- [x] **Step 3: Apply one fix pass**

Update the skill ranges and no-manipulation instruction; replace only the two unqualified draft claims with wording limited to the consulted sources. Do not change the draft's substantive facts or style, approve it, or publish it.

- [x] **Step 4: Verify GREEN, pressure cases, and content invariants**

Run both focused tests and the pressure cases: 89.99 is `REVISAR`; 49.99 is `MARCADO`; 76.7 remains `REVISAR`. Verify the two draft claims are qualified, total remains honestly reported, public text is <=3,000 characters, five hashtags and sources remain, and topic status stays `drafted`.

Updated-skill observations:
- 89.99 remains `REVISAR` even when a one-decimal display rounds to 90.0.
- 49.99 is `MARCADO`, below the 50-point review floor.
- 76.7 remains `REVISAR`; the estimate and wording must not be manipulated just to reach 90.

- [x] **Step 5: Regenerate panel and run the full suite**

Regenerate `research/topics/conteudo_os.html`, confirm the topic is still `drafted`, then run `pytest`. Record the result through `executing-plans/scripts/task-done`.

- [x] **Step 6: Correct ledger ruling and defer the minor**

Correct the helper-path ruling: `task-start` and `task-done` exist under the `executing-plans` skill (the earlier inspection looked in the sibling skill directory). Record the minor opening-agent wording suggestion as deferred; do not make unrelated prose edits.
