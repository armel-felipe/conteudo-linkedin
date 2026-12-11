# Orca Browser Priority Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Orca embedded browser the first web route in this project while preserving the existing browser and publication safety fallbacks.

**Architecture:** Add `orca_browser` as the first explicit route in route contracts and scheduling receipts, ahead of `browser_native`, `agent_desktop`, and `playwright_mcp`. Update all active operational documentation to match; keep Playwright CDP diagnostic-only and retain compatibility for historical receipts.

**Tech Stack:** Python, pytest, YAML receipts, Markdown instructions, Orca CLI.

**Spec:** `docs/superpowers/specs/2026-12-11-orca-browser-priority-design.md`

## Global Constraints

- Route order: `orca_browser → browser_native → agent_desktop → playwright_mcp → stop`.
- `playwright` remains read-only diagnostic and is not a mutation route.
- Fallback only after a route is unavailable or demonstrably failed before dispatch/mutation.
- An auth wall in Orca requires stopping for manual login in that session; never read or enter credentials.
- Ambiguous mutation is fail-closed: inspect state, do not retry through another route.
- Preserve all existing LinkedIn account, preview, slot, confirmation, receipt, file-move, backlog-sync, and browser-cleanup gates.
- Do not change global Orca configuration or other projects.
- Historical receipts that predate the Orca route remain valid.

## Review Focus

- Orca unavailable or not addressable from this session: record the attempt and continue in order; test route prefix and reason.
- Orca auth wall: stop rather than switching to another profile; test the documented fail-closed outcome.
- Orca dispatch or outcome ambiguous: never retry through another route; test that the contract rejects fallback.
- Each fallback route: require an ordered route history with reasons and route-specific attempt evidence; test every effective route.
- Historical receipts: retain acceptance without `orca_browser`; add regression coverage for legacy route histories.

---

### Task 1: Extend route validation and scheduling receipts

**Files:**
- Modify: `scheduling_contract.py`
- Modify: `linkedin_scheduling.py`
- Test: `tests/test_scheduling_contract_visual.py`
- Test: `tests/test_scheduling_skill.py`
- Test: `tests/test_linkedin_scheduling_cli.py`

**Interfaces:**
- `validate_schedule_events(events, route)` accepts the new effective route `orca_browser` and keeps route-specific attempt evidence in event order.
- `validate_receipt(receipt)` accepts new route histories beginning with `orca_browser`, followed by an ordered subset of the existing routes; it continues accepting historical histories beginning with `browser_native`.
- `_route_attempted(route)` returns the new canonical route prefix for the effective route; `complete_receipt(...)` persists route-attempt evidence and route reasons for every attempted route.

- [x] **Step 1: Add failing tests for the Orca-first route sequence**

Add tests that:
- accept `orca_browser` as an effective route with its required attempt event;
- accept a route history `["orca_browser", "browser_native", "agent_desktop"]` for an `agent_desktop` outcome;
- reject a route history that skips/reorders an earlier route;
- reject an Orca outcome that lacks its attempt evidence or required fallback value.

- [x] **Step 2: Run the focused tests and verify they fail**

Run: `pytest -q tests/test_scheduling_contract_visual.py tests/test_scheduling_skill.py tests/test_linkedin_scheduling_cli.py`
Expected: failures because the route and receipt validator do not yet recognize `orca_browser`.

- [x] **Step 3: Implement route and receipt support**

Add route-specific attempt evidence for Orca, update canonical route prefixes and allowed ordered histories, and require non-empty route reasons for every attempted route. Keep old `browser_native`-first histories valid for existing receipts.

- [x] **Step 4: Run focused tests and verify they pass**

Run: `pytest -q tests/test_scheduling_contract_visual.py tests/test_scheduling_skill.py tests/test_linkedin_scheduling_cli.py`
Expected: PASS, including legacy receipt tests and the new Orca sequence cases.

### Task 2: Update route contract and operational instructions

**Files:**
- Modify: `AGENTS.md`
- Modify: `docs/browser-route-contract.md`
- Modify: `.agents/skills/publicar-linkedin/SKILL.md`
- Modify: `README.md`
- Modify: `mapa.md`
- Modify: `docs/fluxo-operacao.md`
- Modify: `docs/roadmap.md`
- Test: `tests/test_browser_route_contract.py`
- Test: `tests/test_browser_route_documentation.py`

**Interfaces:**
- `orca_browser` means the Orca CLI's embedded browser tab scoped to the active project worktree.
- The operational instructions use the same exact route order and preserve the existing fallback and fail-closed semantics.
- `browser_native` means the agent harness's embedded browser, distinct from Orca's tab.

- [x] **Step 1: Add failing documentation assertions**

Update contract tests to require the exact Orca-first order, distinguish Orca from the agent-integrated browser, preserve the fallback conditions, and state that `playwright` is diagnostic-only.

- [x] **Step 2: Run the documentation tests and verify they fail**

Run: `pytest -q tests/test_browser_route_contract.py tests/test_browser_route_documentation.py`
Expected: failures because current documentation places `browser_native` first.

- [x] **Step 3: Update active documentation**

Document the route names and priority in all listed active files. In `AGENTS.md` and the LinkedIn skill, require checking Orca CLI/tab availability first; if Orca is unavailable or fails before dispatch, follow the remaining existing chain. Require manual login in the Orca session on auth wall and prohibit fallback after ambiguous mutation.

- [x] **Step 4: Run documentation tests**

Run: `pytest -q tests/test_browser_route_contract.py tests/test_browser_route_documentation.py`
Expected: PASS with all active documentation consistent.

### Task 3: Verify end-to-end safety and consistency

**Files:**
- Test: `tests/test_browser_route_contract.py`
- Test: `tests/test_browser_route_documentation.py`
- Test: route/receipt tests from Task 1

- [x] **Step 1: Add regression coverage for safety boundaries**

Assert that auth walls and ambiguous mutations stop the route sequence, that no later route is authorized after a potentially dispatched action, and that historical receipts remain valid.

- [x] **Step 2: Run focused and full relevant test suites**

Run:
`pytest -q tests/test_browser_route_contract.py tests/test_browser_route_documentation.py tests/test_scheduling_contract_visual.py tests/test_scheduling_skill.py tests/test_linkedin_scheduling_cli.py`

Expected: PASS.

- [x] **Step 3: Run repository checks**

Run: `python scheduling_registry.py --check && python scripts/sync_backlog.py --check`
Expected: both gates pass without changing unrelated artifacts.
