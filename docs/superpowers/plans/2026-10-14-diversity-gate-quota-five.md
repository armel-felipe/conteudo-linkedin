# Diversity Gate and Five-Topic Quota Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ensure only topics passing novelty and a strong semantic-diversity gate enter Block 2, while Block 1 continues discovery until it has five passing topics whenever sufficient valid signals can be found.

**Architecture:** Keep novelty validation and diversity evaluation as independent fail-closed gates. Evaluate candidate topics against published/archived history and each other; record reasons and nearest-topic evidence for rejected topics. Treat five as a target queue size, not permission to relax either gate: discovery may add candidates, and an unmet quota must be reported rather than filled with rejected candidates.

**Tech Stack:** Python, YAML, pytest, existing `novelty_gate.py`, `diversity.py`, `score_opportunities.py`, `editorial_batch.py`, discovery/cluster/score skills, topic HTML generator.

## Global Constraints

- A rejected/penalized topic never becomes eligible for Block 2 and never counts toward the five-topic quota.
- Do not lower thresholds, weaken novelty, reuse one topic twice, or automatically substitute a rejected topic.
- A Block 2 topic selection remains one draft per topic.
- Block 2's frozen queue contains only topics that passed both gates.
- Preserve existing uncommitted workspace changes; inspect diffs before editing and modify only task-related lines.
- If research cannot produce five qualifying topics, report the shortfall and evidence; do not claim the quota was met.

---

### Task 1: Lock the two-gate and quota contract

**Files:**
- Modify: `docs/superpowers/specs/2026-10-14-diversidade-dentro-das-frentes-design.md`
- Modify: `.agents/skills/cluster-signals/SKILL.md`
- Modify: `.agents/skills/score-opportunities/SKILL.md`
- Modify: `.agents/skills/run-editorial-batch/SKILL.md`

- [ ] Update the design to make the similarity threshold a hard eligibility gate, independent from novelty, and define five passing topics as the target batch size.
- [ ] Specify that same-batch candidates are compared with each other, with deterministic selection so near-duplicates cannot both count.
- [ ] Specify replenishment: return to signal discovery/cluster new evidence until five pass, or report an explicit shortfall if evidence is exhausted; never relax gates.
- [ ] Ensure reports distinguish `duplicate` (novelty failure), `too_similar` (diversity failure), and `insufficient_candidates` (quota shortfall).
- [ ] Re-read the edited documents and check for contradictions with the canonical block boundaries.

### Task 2: Make diversity evaluation a fail-closed eligibility gate

**Files:**
- Modify: `diversity.py`
- Modify: `score_opportunities.py`
- Modify: `config/scoring.yaml`
- Test: `tests/test_score_opportunities.py`
- Test: add or update focused tests in `tests/test_diversity.py`

- [ ] Add failing tests proving a candidate below the configured minimum is marked ineligible and cannot be made ready by a high total score.
- [ ] Add failing tests for insufficient/missing diversity classification and missing historical data; unknown dimensions must not be interpreted as proof of distance.
- [ ] Add tests for batch-internal comparisons: keep the best eligible representative by deterministic ranking; block subsequent candidates below the minimum against prior selected candidates.
- [ ] Implement explicit eligibility/rejection metadata with closest topic IDs, overlap dimensions and configured minimum; keep scoring diagnostics separate from gate outcome.
- [ ] Make `score_opportunities` load required published/archived and same-run topic history or fail closed when the gate cannot be evaluated; no silent neutral-distance fallback for production scoring.
- [ ] Run `pytest tests/test_diversity.py tests/test_score_opportunities.py -q`.

### Task 3: Enforce both gates at the Block 2 boundary

**Files:**
- Modify: `editorial_batch.py`
- Test: `tests/test_batch_skill.py`

- [ ] Add failing tests that a `ready_for_research` topic with invalid novelty is rejected, and one marked ready but below the diversity threshold is also rejected.
- [ ] Add a test that an explicit selection containing a rejected ID fails with the exact gate reason and does not substitute another topic.
- [ ] Implement fail-closed validation of both persisted gate results at selection time, using canonical historical topics and the deterministic frozen selection.
- [ ] Ensure numeric selection chooses only topics passing both gates, one output draft per selected topic.
- [ ] Run `pytest tests/test_batch_skill.py -q`.

### Task 4: Replenish Block 1 candidates to five passing topics

**Files:**
- Modify: `.agents/skills/discover-signals/SKILL.md`
- Modify: `.agents/skills/cluster-signals/SKILL.md`
- Modify: `.agents/skills/score-opportunities/SKILL.md`
- Modify: `scripts/generate_topics_html.py`
- Test: `tests/test_generate_topics_html.py` (or the existing generator test module)

- [ ] Define an iterative, bounded discovery loop: discover additional signals and form new candidate topics when fewer than five pass; do not recluster rejected topics as if rejection were reversible.
- [ ] Exclude rejected topics from `ready_for_research` and from the backlog, preserving rejection reason and provenance in topic artifacts/HTML.
- [ ] Report the target, passing count, rejected count by gate, additional discovery rounds, and any shortfall.
- [ ] Add tests for HTML visibility of gate state and quota progress.
- [ ] Run focused discovery/scoring/generator tests and `python scripts/sync_backlog.py --check`.

### Task 5: Verify integration and protect existing workspace edits

**Files:**
- Test: relevant topic, novelty, diversity, scoring, backlog, batch and documentation tests.

- [ ] Inspect `git diff` and confirm no pre-existing user changes were overwritten or included unintentionally.
- [ ] Run focused tests, then the full test suite if runtime allows.
- [ ] Run documentation consistency tests and backlog fail-closed checks.
- [ ] Review a fixture with five clear topics, several near-duplicates, and fewer than five valid signals; verify first case admits exactly five, and second reports shortfall without relaxing gates.
