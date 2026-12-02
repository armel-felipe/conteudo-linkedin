# Author-Origin Topic Bridge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let an author explicitly convert a researched author draft into an author-origin topic that can receive human QA and use the normal LinkedIn scheduling flow, without keyword discovery or discovery-backlog entry.

**Architecture:** Add a shared topic-to-draft resolver that honors an explicit `draft_file` association and preserves legacy filename-stem behavior. On explicit conversion, Modo A persists its evidence brief and a conversion helper writes the author-origin topic, after novelty/diversity gates, at `drafted`. Reuse QA and Block 3 with the resolved topic identity; do not alter `run-editorial-batch` or the Block 1 discovery queue.

**Tech Stack:** Python 3, PyYAML, pytest, existing `novelty_gate.py`, `diversity.py`, and current scheduling modules.

## Global Constraints

- An author-origin topic is created only after explicit author intent to turn the material into a LinkedIn post; saving a draft alone does not convert it.
- Modo B stays conversation-only. Unconverted Modo A stays outside topics/backlog.
- Skip keyword discovery, signals, clustering, opportunity scoring, Block 1 HTML and backlog insertion for author-origin topics.
- Run factual research in Modo A and retain fail-closed novelty and diversity gates before making an author-origin topic eligible for QA.
- Do not fabricate signal IDs or opportunity scores. Record `origin: author_material`, source draft path, evidence brief path, novelty and diversity results.
- A passing author-origin topic starts at `drafted`; it does not receive fabricated `discovered`, `clustered`, `candidate` or `ready_for_research` history.
- Preserve the existing draft path and body. Use an explicit topic-to-draft path association; legacy topic drafts without that field continue to use `path.stem` as `topic_id`.
- Only human QA can set `approved`. Any post-approval edit requires a fresh QA decision.
- Block 3 retains slot validation, authenticated browser confirmation, post-confirmation move, published topic status, and backlog sync. Author-origin topics are never added to the discovery backlog.
- Preserve all pre-existing workspace changes. Do not commit unless explicitly requested.
- The first full-suite run during this continuation reported 7 unrelated failures (2 browser-route contract expectations and 5 checks referencing pre-existing deleted September research fixtures), with 468 passing. Do not restore or edit those unrelated files; final full-suite verification must introduce no new failures beyond this captured state.

---

## File map

- `topic_artifacts.py` (new): resolve topic IDs and topic records from a draft path, with legacy stem fallback and fail-closed ambiguity handling.
- `author_topic.py` (new): validate explicit conversion metadata, run novelty/diversity gates, create an author-origin topic that links to the evidence brief persisted by Modo A, reject overwrite/conflict, and expose a confirmation-gated CLI.
- `linkedin_scheduling.py`: resolve the topic associated with a draft, require recognized approved state, preserve topic ID in receipts, and update `draft_file` after the confirmed move.
- `scheduling_slots.py`, `scheduling_registry.py`, `scheduling_reconciliation.py`: use the shared resolver for author-origin files while retaining legacy IDs.
- `hashtags.py`: resolve a `--draft` path through topic metadata when the filename is not the topic ID; keep fallback hashtag generation for topics without source signals.
- `scripts/generate_topics_html.py`: ensure `origin: author_material` / `status: drafted` records do not appear as Block 1 discovery candidates.
- `.agents/skills/develop-author-material/SKILL.md`, `.agents/skills/qa-draft/SKILL.md`, `.agents/skills/publicar-linkedin/SKILL.md`, `AGENTS.md`, `mapa.md`, `docs/guia-escrita.md`: document the explicit conversion trigger, author-origin topic, QA identity and scheduling behavior.
- `tests/test_topic_artifacts.py`, `tests/test_author_topic.py`: new unit coverage for resolution and conversion.
- `tests/test_linkedin_scheduling_cli.py`, `tests/test_scheduling_reconciliation.py`, `tests/test_scheduling_slots.py`, `tests/test_scheduling_registry.py`, `tests/test_hashtags.py`, `tests/test_topics_html_contract.py`, `tests/test_editorial_quality_contract.py`: regression and contract coverage.

## Task 1: Add the shared topic-to-draft resolver

**Files:** Create `topic_artifacts.py`; create `tests/test_topic_artifacts.py`.

**Interface:**

```python
def resolve_topic_for_draft(
    draft_path: str | Path,
    *,
    topics_dir: str | Path,
    root: str | Path,
) -> tuple[str, dict, Path]:
    """Return (topic_id, topic_record, topic_yaml_path) for one content draft.

    Resolve explicit `draft_file` associations first. For legacy records without
    `draft_file`, allow a match when `draft_path.stem == topic.id`. Raise
    ValueError if no topic matches, more than one topic matches, the path escapes
    the repository root, or an explicit association is stale.
    """
```

- [ ] **Step 1: Write failing resolver tests.** Cover one author-origin record with `draft_file`, one legacy topic using filename-stem fallback, two topics mapped to the same draft, a stale `draft_file`, and a path outside `root`.
- [ ] **Step 2: Run the tests to verify the missing resolver fails.**

Run: `pytest tests/test_topic_artifacts.py -q`

Expected before implementation: collection fails because `topic_artifacts` does not exist.
- [ ] **Step 3: Implement `resolve_topic_for_draft`.** Load every `topics_*.yaml` in `topics_dir`; normalize the draft path relative to `root`; collect exact `draft_file` matches; use a stem match only for records with no explicit `draft_file`; require exactly one match; validate the resolved file is under `content/drafts/` or `content/published/`.
- [ ] **Step 4: Re-run the resolver tests.**

Run: `pytest tests/test_topic_artifacts.py -q`

Expected: all resolver cases pass; duplicate, missing, stale and outside-root links raise `ValueError`.

## Task 2: Create an author-origin topic only after explicit conversion

**Files:** Create `author_topic.py`; create `tests/test_author_topic.py`.

**Interface:**

```python
def make_author_topic_id(title: str, conversion_date: date) -> str:
    """Return `topic_author_<YYYYMMDD>_<ascii_slug>` deterministically."""


def create_author_topic(
    request: dict,
    *,
    root: str | Path,
    topics_file: str | Path,
    recent_topics: list[dict],
    conversion_date: date,
    minimum_distance: float = 7.0,
) -> dict:
    """Create or idempotently return an author-origin topic record.

    `request` contains `explicit_conversion`, `draft_file`,
    `evidence_brief_path`, `title`, `pillars`, `central_question`,
    `possible_thesis`, `author_connection`, `novelty`, and four complete
    `diversity` dimensions. Create a topic with `origin: author_material`,
    `signals: []`, no `scores`, `draft_file`, evidence brief reference, gate
    diagnostics, and status `drafted` only when both gates pass; otherwise
    persist status `blocked` and the exact blocking reasons. Never edit or move
    the draft body, add a backlog block, or silently overwrite a topic.
    """


def main(argv: list[str] | None = None) -> int:
    """Read metadata-only JSON from stdin; require conversion confirmation."""
    # CLI flags: --confirm-conversion, --root, and --conversion-date.
```

- [ ] **Step 1: Write failing tests for the conversion contract.** Test deterministic ID creation from title/date (including accents); no explicit conversion creates nothing; the CLI without `--confirm-conversion` exits before writing; invalid draft/evidence paths fail; a valid new topic records `origin`, `draft_file`, empty signals, no scores and status `drafted`; the YAML topic contains no raw draft text and requests with extra `draft_text`/`diff` fields are rejected; duplicate/missing novelty blocks; missing/`unknown` diversity dimensions block; distance below 7 blocks; missing comparison history blocks; retrying the same identical request is idempotent; an existing conflicting topic ID is not overwritten; and the backlog text remains byte-identical.
- [ ] **Step 2: Run the targeted tests to verify they fail.**

Run: `pytest tests/test_author_topic.py -q`

Expected before implementation: collection fails because `author_topic` does not exist.
- [ ] **Step 3: Implement the conversion function and confirmation-gated CLI.** Require `explicit_conversion is True`; resolve an existing author topic by `draft_file` before generating a new ID; otherwise derive the ID with `make_author_topic_id(title, conversion_date)`; require the draft and evidence brief to exist under the authorized project directories; validate required topic fields and all four non-empty diversity dimensions; call `novelty_gate.validate_novelty` against published/archived topic records; call `diversity.topic_distance` against published/archived topics plus active `candidate`, `ready_for_research`, `researched`, `drafted` and `approved` topics, excluding the current ID; fail closed when required comparison history is unavailable; atomically append the topic record without touching the backlog or draft; return `created`, `existing_identical`, or `blocked` with reasons. `main()` must reject requests unless `--confirm-conversion` is present, read only metadata JSON from stdin, compute the author-local conversion date unless `--conversion-date` is passed, load comparison topics from `research/topics/`, and write `topics_<date>.yaml` under the configured root. The CLI must never read the draft body. The conversion workflow persists the evidence brief only after explicit conversion and passes its validated path to this function; this helper must not overwrite the brief.
- [ ] **Step 4: Re-run conversion tests.**

Run: `pytest tests/test_author_topic.py -q`

Expected: all success, gate-failure, idempotence and no-backlog-mutation tests pass.

## Task 3: Integrate path resolution through QA and Block 3

**Files:** Modify `linkedin_scheduling.py`, `scheduling_slots.py`, `scheduling_registry.py`, `scheduling_reconciliation.py`, `hashtags.py`; update `tests/test_linkedin_scheduling_cli.py`, `tests/test_scheduling_slots.py`, `tests/test_scheduling_registry.py`, `tests/test_scheduling_reconciliation.py`, `tests/test_hashtags.py`.

- [ ] **Step 1: Add failing tests for author-origin path resolution.** Build a topic ID `topic_author_20261030_decision_latency` linked to `content/drafts/rascunho-prorrogacao-horario-votacao.md`. Verify scheduling validation, slot/registry identity, reconciliation, hashtag lookup and post-move update all use that topic ID even though it differs from `path.stem`. Verify legacy stem-based topic tests still pass.
- [ ] **Step 2: Run the affected tests to verify the new author-origin cases fail.**

Run: `pytest tests/test_linkedin_scheduling_cli.py tests/test_scheduling_slots.py tests/test_scheduling_registry.py tests/test_scheduling_reconciliation.py tests/test_hashtags.py -q`

Expected before integration: author-origin mapping assertions fail because consumers derive IDs from the filename stem.
- [ ] **Step 3: Integrate the resolver.** Add the topic-directory parameter where a function is directly tested; use the repository default in CLI entry points. Scheduling validation must require a matching topic whose status is `approved` plus the existing `<!-- approved -->` marker. Receipts carry the resolved topic ID. Slot checks and registry conflict records use the resolved ID. `move_after_confirmation` changes the topic `draft_file` to the published path only after valid browser confirmation and sets the topic status to `published`. Hashtag `--draft` lookup resolves via the topic association; an empty signal list uses the existing topic mechanism/pillar fallback. Reconciliation resolves by association, then checks expected topic status. Legacy records without `draft_file` continue using `path.stem`.
- [ ] **Step 4: Re-run scheduling and hashtag regression tests.**

Run: `pytest tests/test_linkedin_scheduling_cli.py tests/test_scheduling_slots.py tests/test_scheduling_registry.py tests/test_scheduling_reconciliation.py tests/test_hashtags.py -q`

Expected: author-origin association and all legacy scheduling/hashtag cases pass.

## Task 4: Document the author-origin lifecycle and enforce the Block 1 boundary

**Files:** Modify `AGENTS.md`, `.agents/skills/develop-author-material/SKILL.md`, `.agents/skills/qa-draft/SKILL.md`, `.agents/skills/publicar-linkedin/SKILL.md`, `mapa.md`, `docs/guia-escrita.md`, `scripts/generate_topics_html.py`; update `tests/test_editorial_quality_contract.py` and `tests/test_topics_html_contract.py`.

- [ ] **Step 1: Write failing documentation-contract tests.** Assert that explicit author-to-post intent creates an author-origin topic; save-only and Modo B do not; author topics skip keyword discovery/backlog but keep novelty/diversity; QA requires a matching topic and human decision; topic/draft resolution uses `draft_file`; Block 3 remains unchanged; and Block 1 HTML does not display author-origin `drafted` topics as discovery candidates.
- [ ] **Step 2: Run the docs tests to verify the new contract is absent.**

Run: `pytest tests/test_editorial_quality_contract.py tests/test_topics_html_contract.py -q`

Expected before documentation changes: new assertions fail.
- [ ] **Step 3: Update the skills and `AGENTS.md` with one consistent trigger and sequence.** Modo B stays unchanged; Modo A converts only on explicit post intent; after Modo A completes research/draft, the topic creator applies gates and links the draft; QA approval and Block 3 remain explicit. Update `mapa.md` and `guia-escrita.md` only for the author-origin hashtag fallback. Filter author-origin topics from Block 1 candidate/ready HTML cards without altering the required HTML for discovery topics.
- [ ] **Step 4: Re-run documentation-contract tests.**

Run: `pytest tests/test_editorial_quality_contract.py tests/test_topics_html_contract.py -q`

Expected: all new author-origin boundary and consistency assertions pass.

## Task 5: Convert the current author draft to a topic after the bridge is implemented

**Files:** `content/drafts/rascunho-prorrogacao-horario-votacao.md`; the conversion creates one dated `research/topics/topics_YYYY-MM-DD.yaml` entry and one linked `research/briefs/<topic_id>.md` evidence brief. It must not change the draft body, filename, backlog, or approval marker.

- [ ] **Step 1: Verify conversion is still explicitly requested and the current draft exists.** If the file is absent or the author withdraws conversion intent, stop without creating a topic.
- [ ] **Step 2: Derive the stable topic ID from the user's local date and title.** Call `make_author_topic_id(title, conversion_date)`; the ID format is `topic_author_<YYYYMMDD>_<ascii_slug>`.
- [ ] **Step 3: Persist the evidence brief from the already-researched factual record.** Save it at `research/briefs/<topic_id>.md`, containing the verified claim/source ledger and limitations; do not copy the full post into the topic metadata or evidence brief.
- [ ] **Step 4: Build the author-origin topic candidate.** Use `origin: author_material`, `draft_file: content/drafts/rascunho-prorrogacao-horario-votacao.md`, the generated `topic_id`, the selected pillar, central question, thesis, novelty comparison, and all four diversity dimensions. Do not create signals, scores, or a backlog block.
- [ ] **Step 5: Run the novelty/diversity conversion gates.** If either fails, persist/report only the blocked author-origin topic and gate reasons; do not approve or schedule. If both pass, create status `drafted` and stop for human QA.
- [ ] **Step 6: Present the topic ID, gate results and exact current draft for QA.** Do not add the `approved` marker, schedule, move the file, or treat the earlier scheduling request as approval of text edited afterward.

Run the conversion tests from Tasks 1–3 before applying the conversion to the real draft.

## Task 6: End-to-end verification and review

**Files:** No new files; verify the Task 1–4 changes and existing batch/backlog contracts.

- [ ] **Step 1: Run the focused author-origin/scheduling/doc suite.**

Run: `pytest tests/test_topic_artifacts.py tests/test_author_topic.py tests/test_linkedin_scheduling_cli.py tests/test_scheduling_slots.py tests/test_scheduling_registry.py tests/test_scheduling_reconciliation.py tests/test_hashtags.py tests/test_editorial_quality_contract.py tests/test_topics_html_contract.py -q`

Expected: PASS; author-origin topics link to the unchanged draft, gates are fail-closed, and standard approval/scheduling checks remain intact.
- [ ] **Step 2: Run topic discovery/backlog regression tests.**

Run: `pytest tests/test_score_opportunities.py tests/test_novelty_gate.py tests/test_batch_skill.py tests/test_documentation_consistency.py -q`

Expected: PASS; no author-origin topic enters the discovery backlog or changes the five-topic discovery contract.
- [ ] **Step 3: Run the full test suite and whitespace check.**

Run: `pytest -q && git diff --check`

Expected: focused tests pass; the full suite has no new failures beyond the 7 recorded baseline failures; `git diff --check` reports no whitespace errors. Do not commit; commit only if the author explicitly requests it.
