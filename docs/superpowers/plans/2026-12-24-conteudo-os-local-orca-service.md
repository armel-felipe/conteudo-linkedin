# conteudo_os Local Orca Service Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Open current topic YAMLs, signal YAMLs, briefs, drafts, and backlog as native Orca file tabs while keeping the dashboard open.

**Architecture:** Serve the generated dashboard and a narrow artifact-opening API from one Python service bound to `127.0.0.1:8766`. The browser sends same-origin POST requests containing repository-relative paths; the service recomputes the current allowlist, validates the target, then invokes the Orca CLI without a shell.

**Tech Stack:** Python standard library `http.server` and `subprocess`, generated HTML/JavaScript, pytest, Orca CLI.

**Spec:** `docs/superpowers/specs/2026-12-24-conteudo-os-local-orca-service-design.md`

## Global Constraints

- Bind only to `127.0.0.1:8766`; serve only the dashboard and the artifact-opening route.
- Accept only relative paths currently linked by active topic cards, discovered signals without a topic, or the backlog; reject missing files, traversal, and symlinks outside the repository.
- Validate the request host and same-origin `Origin`; do not support requests from `file://` pages or external sites.
- Invoke Orca with an argument list, without a shell, using `orca file open <absolute-path> --focus --json` and `cwd=project_root`.
- Discover Orca from `PATH`, then `/Applications/Orca.app/Contents/Resources/bin/orca`; report missing or failing CLI calls without falling back to `/usr/bin/open`.
- Keep external source links unchanged and do not alter topic, signal, brief, draft, or backlog content.
- Preserve unrelated working-tree changes. Do not stage, commit, or push as part of this repair unless explicitly requested.

## Review Focus

- **Stale or unlinked artifact:** a file that exists but is no longer shown by the current dashboard must be rejected; test in Task 1.
- **Traversal, absolute path, or external symlink:** reject without invoking Orca; test in Task 1.
- **Spaces and Unicode:** pass the exact resolved path as one subprocess argument; test in Task 1.
- **Foreign origin or host:** reject the POST even when the path is allowlisted; test in Task 1.
- **Orca missing or failing:** return an error and never call the default macOS opener; test in Task 1.
- **Unexpected bind address:** the default server must listen only on `127.0.0.1`; test in Task 1.

---

### Task 1: Add the loopback dashboard and safe Orca route

**Files:**
- Modify: `scripts/conteudo_os_data.py`
- Create: `scripts/conteudo_os_dashboard_server.py`
- Test: `tests/test_conteudo_os_dashboard_server.py`

**Interfaces:**
- `dashboard_openable_paths(data: DashboardData, root: Path) -> set[str]` returns repository-relative paths currently exposed by the dashboard.
- `resolve_openable_artifact(root: Path, relative_path: str) -> Path` returns the resolved allowed file or raises `ValueError`/`FileNotFoundError`.
- `open_artifact(root: Path, relative_path: str, *, orca_executable: str | None = None, run: Callable[..., Any] | None = None) -> None` validates the path and invokes Orca; when omitted, resolve `subprocess.run` at call time.
- `create_server(root: Path, port: int = 8766) -> ThreadingHTTPServer` binds only to `127.0.0.1` and serves `GET /` and `POST /api/open`.
- `POST /api/open` accepts `{"path": "<repository-relative-path>"}` and returns `202 {"status": "opening"}` on success.

- [x] **Step 1: Write failing service tests**

  Add `test_server_binds_to_loopback_by_default`, `test_server_serves_dashboard_at_root`, `test_open_route_invokes_orca_for_current_artifact`, `test_open_route_rejects_artifact_after_topic_leaves_dashboard`, `test_open_route_preserves_spaced_unicode_path`, `test_open_route_rejects_missing_unlisted_traversing_absolute_and_external_symlink_paths`, `test_open_route_rejects_foreign_host_and_origin`, `test_open_route_uses_orca_bundle_cli_when_not_in_path`, and `test_open_route_reports_missing_or_failing_orca_without_fallback`. Assert exact command arguments, resolved path as one argument, `cwd=root`, and that rejected requests never call the mocked process.

- [x] **Step 2: Run the service tests to confirm they fail**

  Run: `pytest tests/test_conteudo_os_dashboard_server.py -q`

  Expected: FAIL because the service and allowlist interface do not exist.

- [x] **Step 3: Implement the current dashboard allowlist and service**

  Build the allowlist from `DashboardData`, reusing the existing artifact-family and resolved-path checks. Serve only the generated dashboard at `/`; accept only the same-origin JSON POST; discover Orca from `PATH` or the bundle fallback; return clear 4xx/503 JSON errors without invoking another application.

- [x] **Step 4: Run the service tests**

  Run: `pytest tests/test_conteudo_os_dashboard_server.py -q`

  Expected: PASS, with invalid requests never reaching the mocked Orca process.

### Task 2: Route dashboard artifact controls through the service

**Files:**
- Modify: `scripts/generate_conteudo_os.py`
- Modify: `scripts/generate_topics_html.py`
- Test: `tests/test_conteudo_os.py`
- Test: `tests/test_topics_html_contract.py`

**Interfaces:**
- Dashboard-only artifact controls render as buttons carrying a validated repository-relative `data-open-path`; invalid artifacts remain unavailable labels.
- Historical `_card(...)` calls without dashboard path validation keep their existing plain-link output.
- The generated page sends same-origin JSON POSTs to `/api/open`, announces opening/success/failure accessibly, and never navigates to a local artifact URL.

- [x] **Step 1: Write failing renderer and interaction-contract tests**

  Add `test_dashboard_local_artifact_actions_post_to_same_origin`, `test_dashboard_unassigned_signals_use_open_buttons`, `test_dashboard_external_sources_and_historical_cards_remain_links`, and `test_dashboard_open_action_has_accessible_pending_success_and_error_states`. Assert that each current local action has only a validated relative `data-open-path`, with no direct local `href`.

- [x] **Step 2: Run the focused dashboard tests to confirm failure**

  Run: `pytest tests/test_conteudo_os.py tests/test_topics_html_contract.py -q`

  Expected: FAIL because local actions are still direct anchors.

- [x] **Step 3: Implement button rendering and same-origin POST behavior**

  Preserve labels and path validation. Disable the clicked button while opening, show a visible error if the service is unavailable or rejects the request, and keep external source links unchanged.

- [x] **Step 4: Run the focused dashboard tests**

  Run: `pytest tests/test_conteudo_os.py tests/test_topics_html_contract.py -q`

  Expected: PASS, including historical renderer compatibility and unsafe-path regressions.

### Task 3: Document operation and regenerate the current panel

**Files:**
- Modify: `README.md`
- Modify: `docs/superpowers/specs/2026-12-23-conteudo-os-direct-local-links-design.md`
- Modify: `docs/superpowers/plans/2026-12-23-conteudo-os-direct-local-links.md`
- Regenerate: `research/topics/conteudo_os.html`

- [x] **Step 1: Update the operating instructions and superseded records**

  Document `python scripts/conteudo_os_dashboard_server.py`, the panel URL `http://127.0.0.1:8766/`, and stopping with Ctrl+C. Mark the direct-links spec and plan as superseded by the approved local-service spec and this plan.

- [x] **Step 2: Regenerate the panel from current workspace inputs**

  Run: `python scripts/generate_conteudo_os.py`

  Expected: the generated dashboard contains the button-based same-origin flow and reflects current input files. Do not edit or stage existing topic YAML changes.

- [x] **Step 3: Run automated final verification**

  Run: `pytest -q`

  Expected: all repository tests pass.

  Run: `git diff --check`

  Expected: exit code 0. Inspect the diff to confirm unrelated working-tree files remain untouched and no direct local artifact anchors remain in the generated panel.

- [x] **Step 4: Verify the Orca end-to-end path**

  Start the documented service and open `http://127.0.0.1:8766/` in Orca. Click one YAML and one Markdown action; confirm each opens as an Orca file tab and the dashboard remains open. Stop the service after the check.
