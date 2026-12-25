# conteudo_os native links and copy IDs Implementation Plan

> **Superseded:** This helper/native-opening plan is historical. The current approved behavior is in `docs/superpowers/specs/2026-12-23-conteudo-os-direct-local-links-design.md` and the execution plan `docs/superpowers/plans/2026-12-23-conteudo-os-direct-local-links.md`.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add one-click topic ID copying and route local artifact links through a loopback helper that opens files as native Orca tabs.

**Architecture:** Keep `conteudo_os.html` as the generated local file. A small Python HTTP helper on `127.0.0.1:8766` validates requested project artifacts and dispatches to `orca file open` only for originless Electron requests. The generated page calls the helper without navigating away; topic cards gain an accessible copy button with a clipboard fallback.

**Tech Stack:** Python standard library, generated inline HTML/CSS/JavaScript, pytest, Orca CLI.

**Spec:** `docs/superpowers/specs/2026-12-23-conteudo-os-copy-and-native-open-design.md`

## Global Constraints

- The helper binds only to `127.0.0.1` and accepts only paths currently linked by active topic cards, unassigned discovered signals, or the dashboard backlog link.
- Use argument-list subprocess calls; never invoke a shell or hard-code VS Code.
- Only originless Electron requests route to `orca file open`; requests with an `Origin` header, including `null`, are rejected.
- Keep `research/topics/conteudo_os.html` as the generated panel and preserve existing labels, filters, and card data.
- No dependency installation, network exposure, content editing, or pipeline state changes.
- The helper must be explicitly started and stopped by the user; the panel should explain when it is unavailable.

## Review Focus

- **Helper unavailable from a `file://` page:** report a clear inline message and do not navigate to raw Markdown; test in Task 2.
- **Origin or private-network preflight:** accept only the observed originless Electron GET; accept the required Electron preflight and reject opaque-origin GETs; test in Task 1.
- **Traversal, absolute paths, and symlinks:** reject paths resolving outside approved repository locations; test in Task 1.
- **Renderer fallback for unsafe links:** never leave an invalid local target as a raw relative link when the helper refuses it; render an unavailable label instead, including the header backlog link. Test default-draft, unassigned-signal, and backlog symlinks.
- **Malformed historical IDs:** preserve empty display for an explicit null ID and never offer to copy an invalid/non-string ID.
- **Inactive artifacts:** reject existing historical/unlinked files even when they match an allowed directory and extension; test in Task 1.
- **Spaces, Unicode, and URL encoding:** resolve the intended artifact without truncation or path corruption; test in Task 1.
- **Orca CLI missing or failing in an Electron browser:** show a failure rather than silently opening another editor; test in Task 1.
- **Preflight ambiguity and assistive feedback:** reject duplicate request headers; keep the live region mounted and let actionable errors remain until dismissed.

---

### Task 1: Secure local artifact-opening helper

**Files:**
- Create: `scripts/conteudo_os_open_helper.py`
- Test: `tests/test_conteudo_os_open_helper.py`

**Interfaces:**
- Produces `resolve_artifact(root: Path, relative_path: str) -> Path`, which validates an allowed relative artifact path and returns its resolved path.
- Produces `open_artifact(root: Path, relative_path: str, user_agent: str, *, orca_executable: str | None = None, run: Callable[..., Any] = subprocess.run) -> str`, which invokes `orca file open` and returns `"orca"`.
- Produces `create_server(root: Path, host: str = "127.0.0.1", port: int = 8766) -> ThreadingHTTPServer`, serving `GET /open?path=...` and the required CORS/private-network preflight.
- Provides `main() -> int` as the explicit `python scripts/conteudo_os_open_helper.py` entrypoint; discover the Orca CLI with `shutil.which("orca")` unless a test injects `orca_executable`.

- [ ] **Step 1: Write failing path and dispatch tests**

Add tests for currently linked topic/signal/brief/draft/backlog paths, an existing but unlinked artifact, filenames containing spaces and Unicode, missing files, absolute paths, traversal, and symlinks outside the repository. Mock subprocess calls and assert:
  - Electron user agent invokes `[orca_executable, "file", "open", relative_path]` with `cwd=root`.
  - Non-Electron requests are rejected by the HTTP route.
  - Missing Orca CLI or subprocess failure under Electron raises a clear helper error and does not dispatch to another application.
  - An originless Electron request dispatches once and returns success; requests with `Origin: null`, `file://`, or a foreign origin are rejected; Electron `OPTIONS` returns the required private-network CORS headers.

- [ ] **Step 2: Run helper tests to verify they fail**

Run: `pytest tests/test_conteudo_os_open_helper.py -q`  
Expected: FAIL because the helper module and functions do not exist.

- [ ] **Step 3: Implement path validation and native dispatch**

Derive the allowlist from the current dashboard data: topic YAMLs linked by active topic cards, referenced signal YAMLs, registered/default brief and draft files for active topics, discovered signals without a topic, and the backlog. Keep directory/extension and resolved-path checks as a second boundary. Recompute from current data when opening an artifact. Keep the helper bound to loopback and reject requests with any `Origin`; handle only the observed originless Electron GET and its `/open` private-network preflight.

- [ ] **Step 4: Run helper tests to verify they pass**

Run: `pytest tests/test_conteudo_os_open_helper.py -q`  
Expected: PASS, including the five failure modes listed in Review Focus.

### Task 2: Copy-ID control and helper-backed dashboard links

**Files:**
- Modify: `scripts/generate_topics_html.py` — optional copy button and open-path metadata in shared cards, disabled by default for historical output.
- Modify: `scripts/generate_conteudo_os.py` — enable copy controls, mark all local artifact links (including header backlog and unassigned-signal links), add copy/open feedback and interactions.
- Modify: `tests/test_conteudo_os.py`
- Modify: `tests/test_topics_html_contract.py` — ensure historical renderer output remains unchanged by default.

**Interfaces:**
- The shared `_card(...)` renderer gains an optional `copy_id_button: bool = False` and `open_paths: dict[str, str] | None = None`; existing callers retain current behavior.
- Dashboard links expose their repository-relative target in `data-open-path`; the browser click handler delegates to `http://127.0.0.1:8766/open`.

- [ ] **Step 1: Write failing dashboard assertions**

Assert each topic card includes a labeled two-square copy button carrying only that topic ID; all local artifact links carry the correct repository-relative `data-open-path`; external source links remain ordinary URLs; and the inline behavior includes copy fallback plus a clear helper-unavailable message.

- [ ] **Step 2: Run the focused dashboard test to verify it fails**

Run: `pytest tests/test_conteudo_os.py::test_dashboard_groups_active_topics_and_renders_local_controls -q`  
Expected: FAIL because copy controls and helper metadata are absent.

- [ ] **Step 3: Implement the optional shared-card attributes and dashboard interactions**

Keep the historical renderer unchanged by default. Add a keyboard-focusable copy button beside each topic ID, use `navigator.clipboard.writeText` with a temporary-textarea fallback, and announce success through a small `aria-live` status. Intercept only local artifact links, send their encoded paths to the helper, keep the dashboard in place, and show a useful error if the helper cannot be reached.

- [ ] **Step 4: Run dashboard tests to verify they pass**

Run: `pytest tests/test_conteudo_os.py tests/test_topics_html_contract.py -q`  
Expected: PASS, including existing grouping, artifact-path, generation-preservation, and historical-renderer checks.

### Task 3: Document helper operation and verify end-to-end behavior

**Files:**
- Modify: `README.md` — add the helper start/stop instructions near the `conteudo_os` panel guidance.

- [ ] **Step 1: Document the explicit local helper command**

Document `python scripts/conteudo_os_open_helper.py` and stopping it with `Ctrl+C`, including that it listens only on loopback and is required for app-opening links.

- [ ] **Step 2: Run the focused and repository test suites**

Run: `pytest tests/test_conteudo_os_open_helper.py tests/test_conteudo_os.py -q`  
Expected: PASS.

Run: `pytest -q`  
Expected: PASS.

- [ ] **Step 3: Manually verify the Orca path**

With the helper running, click a draft link in the existing Orca-integrated panel and confirm the draft opens as a native Orca file tab while the panel remains open. Verify ID copy, keyboard focus visibility, and the helper-unavailable message.

### Task 4: Apply security review feedback

- [x] Reject every GET carrying `Origin`, including opaque `null` and `file://`; retain only the observed originless Electron route.
- [x] Reject malformed/traversal paths, support nested briefs/drafts, surface actionable helper errors, and clean up clipboard fallback state.
- [x] Keep historical card output free of whitespace-only lines and update the security contract and README.
- [x] Reject empty, whitespace-only and duplicate `Origin` headers; narrow preflight by route and private-network request header.
- [x] Return JSON for filesystem stat failures, restrict authorization to current dashboard links, and bootstrap package imports for direct script execution.
- [x] Reject conflicting duplicate preflight headers.
- [x] Render unsafe/out-of-repository local artifacts as unavailable labels, never raw links; keep historical renderer behavior unchanged.
- [x] Keep the status live region mounted and make actionable error notices dismissible.
- [x] Validate the header backlog link against the same supported-path policy and preserve empty output for null historical IDs.
