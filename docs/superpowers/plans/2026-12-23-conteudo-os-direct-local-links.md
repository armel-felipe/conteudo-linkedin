# Direct Local Links Implementation Plan

> **Superseded:** The dashboard now opens artifacts through the approved local Orca service design in `docs/superpowers/specs/2026-12-24-conteudo-os-local-orca-service-design.md` and implementation plan `docs/superpowers/plans/2026-12-24-conteudo-os-local-orca-service.md`.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let dashboard artifact links open local YAML/Markdown in a new Orca browser tab without requiring a helper process.

**Architecture:** Keep the existing path-family and resolved-path validation, but render eligible local artifacts as ordinary links with `target="_blank"` and `rel="noopener"`. Remove the helper fetch path and the now-unused helper module/operation instructions; preserve the topic-ID clipboard interaction and external source links.

**Tech Stack:** Python, generated HTML/CSS/JavaScript, pytest, Orca browser.

**Spec:** `docs/superpowers/specs/2026-12-23-conteudo-os-direct-local-links-design.md`

## Global Constraints

- Only current supported artifacts inside the repository may have local `href` values; unsafe symlinks remain unavailable.
- Local artifact links open in a new browser tab and leave the operational dashboard open.
- Do not invoke the loopback helper from dashboard JavaScript or require a process in Terminal.
- Keep external source links and copy-ID behavior unchanged.
- Preserve historical topic-card output by default.
- Preserve unrelated working-tree files and do not commit.

## Review Focus

- **Unsafe artifact symlink:** a target outside the repository remains a non-link/unavailable label; cover topic, signal, and backlog cases in Task 1.
- **Missing artifact:** a supported-looking but absent backlog file remains unavailable; cover the header and card links in Task 1.
- **New-tab behavior:** every supported local artifact link uses `_blank` and `noopener`; cover header, card, and unassigned-signal links in Task 1.
- **Space/Unicode paths:** browser href encoding still identifies the exact local artifact; cover existing spaced-path fixture in Task 1.
- **Helper absence:** the dashboard makes no loopback request and no longer shows startup instructions; cover generated page behavior in Task 1.
- **External sources and copy IDs:** external links remain unchanged and ID copy still works; retain focused dashboard assertions in Task 1.

---

### Task 1: Render direct local links

**Files:**
- Modify: `scripts/generate_conteudo_os.py`
- Modify: `scripts/generate_topics_html.py`
- Test: `tests/test_conteudo_os.py`
- Test: `tests/test_topics_html_contract.py`

**Interfaces:**
- Keep `dashboard_artifact_relative_path`, `dashboard_backlog_relative_path`, and `topic_openable_paths` as the safety boundary for visible local artifacts.
- Shared card rendering continues to accept optional dashboard path validation, but emits ordinary local links rather than `data-open-path` helper metadata.
- Header backlog and unassigned signals use the same supported-path checks as topic-card links.

- [x] **Step 1: Write failing direct-link assertions**

Update the dashboard test to assert that all supported local artifact anchors (topic YAML, signal YAML, brief, draft, backlog header/card, and unassigned signal) have encoded local `href` values, `target="_blank"`, and `rel="noopener"`. Assert that missing backlog and topic/signal/backlog paths behind external symlinks have no `href`. Assert the generated dashboard has no `data-open-path`, loopback helper URL, or helper-startup message. Retain assertions that external source links and copy-ID markup remain present.

- [x] **Step 2: Run dashboard tests and verify the new behavior fails**

Run: `pytest tests/test_conteudo_os.py::test_dashboard_groups_active_topics_and_renders_local_controls tests/test_conteudo_os.py::test_local_links_are_direct_and_safe tests/test_topics_html_contract.py::test_historical_cards_keep_plain_id_and_links_by_default -q`
Expected: FAIL because current local links still carry helper metadata/interception rather than opening directly in a new tab.

- [x] **Step 3: Implement direct links**

In the shared card renderer, retain the safe-path check and render valid local anchors with `target="_blank" rel="noopener"`; keep unsafe destinations as unavailable labels and leave historical calls unchanged. Apply the same attributes to header backlog and unassigned-signal anchors. Remove the artifact-click `fetch` handler and the helper-specific failure notice while preserving copy-ID feedback.

- [x] **Step 4: Run focused dashboard and historical tests**

Run: `pytest tests/test_conteudo_os.py tests/test_topics_html_contract.py -q`
Expected: PASS, including safe symlink behavior, Unicode/spaced hrefs, external links, copy ID, and historical output.

### Task 2: Remove the obsolete helper path

**Files:**
- Delete: `scripts/conteudo_os_open_helper.py`
- Delete: `tests/test_conteudo_os_open_helper.py`
- Modify: `README.md`
- Modify: `scripts/conteudo_os_data.py`
- Modify: `tests/test_conteudo_os.py`
- Modify: `docs/superpowers/specs/2026-12-23-conteudo-os-copy-and-native-open-design.md`
- Modify: `docs/superpowers/plans/2026-12-23-conteudo-os-native-links.md`
- Modify: `.superpowers/sdd/2026-12-23-conteudo-os-native-links/progress.md`
- Regenerate: `research/topics/conteudo_os.html`

**Interfaces:**
- The dashboard no longer starts or calls the helper.
- The direct-links spec becomes the current contract; the helper/native-open spec and plan are marked superseded and point to the direct-links replacement.

- [x] **Step 1: Remove stale helper instructions and artifacts**

Remove the README’s helper start/stop instructions, mark the earlier helper/native-open spec and plan as superseded by the approved direct-links spec/plan, remove the helper-only `dashboard_openable_paths` function and its assertions, and remove the helper script/tests that no longer have a caller. Keep the resolved path-family checks that the direct-link renderer still uses.

- [x] **Step 2: Regenerate the operational dashboard**

Run: `python scripts/generate_conteudo_os.py`
Expected: writes `research/topics/conteudo_os.html` from current working-tree inputs, preserving existing unrelated source changes.

- [x] **Step 3: Verify the full suite and final diff**

Run: `pytest -q`
Expected: all repository tests pass.

Run: `git diff --check`
Expected: exit code 0 with no output.

Inspect generated local anchors and confirm every one has `target="_blank"` and `rel="noopener"`, unsafe targets have no `href`, and no helper endpoint or startup message remains in the current dashboard.
