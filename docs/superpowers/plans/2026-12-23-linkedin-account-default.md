# LinkedIn Expected Account Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Configure the expected LinkedIn account once and ask the author to confirm only when the visible account differs or cannot be read.

**Architecture:** Keep the account name in the ignored local `.env`, expose the same default in `.env.example`, and persist the comparison rule in the project contract and publishing skill. No runtime loader or account-switching code is needed because the workflow is browser-assisted.

**Tech Stack:** Markdown, dotenv-style configuration, Python/pytest contract tests.

**Spec:** `docs/superpowers/specs/2026-12-23-linkedin-account-default-design.md`

## Global Constraints

- Expected account default: `Felipe Armel Dias da Silva`.
- Read only `LINKEDIN_EXPECTED_ACCOUNT` from `.env`; never source the entire file or print other entries.
- Matching visible account means proceed without another author confirmation.
- A different, missing, or unreadable account means stop before mutation and request human intervention.
- Never read, request, or enter LinkedIn credentials.
- Keep `.env` ignored by Git; document the local value in `.env.example`.

## Review Focus

- Missing or empty variable: the publishing flow must stop before mutation and ask for setup.
- Visible name differs from the configured value: do not publish or schedule; ask the author to resolve the account mismatch.
- Account identity cannot be read, including a login/authwall: stop; do not infer the account or attempt credentials.
- Visible accessibility text includes UI decoration such as “Eu”: compare the account name itself, not unrelated control-label suffixes.
- `.env` contains unrelated secrets: inspect only the named key; never source or display the full file.

---

### Task 1: Persist and test the expected-account contract

**Files:**
- Create: `tests/test_linkedin_account_config.py`
- Modify: `.env` (ignored local configuration; update only the named key)
- Modify: `.env.example`
- Modify: `AGENTS.md`
- Modify: `docs/browser-route-contract.md`
- Modify: `.agents/skills/publicar-linkedin/SKILL.md`
- Modify: `tests/test_browser_route_contract.py`

**Interfaces:**
- Configuration key: `LINKEDIN_EXPECTED_ACCOUNT`, value `Felipe Armel Dias da Silva`.
- Contract: exact account-name match proceeds without confirmation; missing, unreadable, or different account stops before any LinkedIn mutation.

- [x] **Step 1: Write the failing configuration and route-contract tests**

Add `test_linkedin_account_config.py` with `test_expected_account_example_value_is_readable`, parsing `.env.example` and asserting the exact key/default. Update the account assertions in `tests/test_browser_route_contract.py` to require the configured-name match rule and fail-closed mismatch rule, replacing the old unconditional author-confirmation expectation.

- [x] **Step 2: Run the focused tests and confirm they fail**

Run: `pytest tests/test_linkedin_account_config.py tests/test_browser_route_contract.py::test_orca_route_uses_expected_account_without_reconfirmation_on_match tests/test_browser_route_contract.py::test_wrong_or_unreadable_account_stops_without_switching_profiles -q`

Expected: FAIL because the example value is absent and the existing route contract still requires unconditional author confirmation.

- [x] **Step 3: Run baseline pressure scenarios before editing the publishing skill**

Using fresh agents without the new account rule, run three realistic scenarios with combined time, authority, and convenience pressure: matching visible account and configured expected name but no confirmation in the current session; different visible account; missing/unreadable expected account. Record the choices and exact rationalizations in the plan workspace before editing the skill.

- [x] **Step 4: Set the local value and update the project contract**

Add or replace only `LINKEDIN_EXPECTED_ACCOUNT` in `.env` using the quoted value; add `LINKEDIN_EXPECTED_ACCOUNT="Felipe Armel Dias da Silva"` to `.env.example`. Update the project contract, browser-route contract, and publishing skill to require reading only this key, comparing the visible account name itself (not UI label suffixes), proceeding without a prompt on a match, and stopping on mismatch, missing configuration, or unreadable identity. Do not use `source .env`.

- [x] **Step 5: Run focused tests and repeat pressure scenarios with the updated skill**

Run: `pytest tests/test_linkedin_account_config.py tests/test_scheduling_skill.py tests/test_browser_route_contract.py -q`

Expected: PASS, with the expected-account behavior covered consistently across project instructions and the browser workflow.

- [x] **Step 6: Verify local configuration safety**

Run a targeted check that reads and prints only `LINKEDIN_EXPECTED_ACCOUNT`, confirms `.env` remains ignored, and runs `git diff --check`.

Expected: the configured name matches the approved default, no unrelated `.env` values are emitted, and the diff check is clean.

## Post-review refinements

- [x] Require exact account-name equality after removing only UI decoration in the project contract, browser-route contract, and publishing skill.
- [x] Explicitly forbid account/profile switching to bypass a mismatch in `AGENTS.md`.
- [x] After any manual login, re-read the visible account and reapply the gate; matching identity proceeds without author confirmation.
- [x] Add regression tests for exact-match wording, no-switch policy, and post-login gate reapplication.
- [x] Verify with `pytest tests/test_linkedin_account_config.py tests/test_browser_route_contract.py tests/test_scheduling_skill.py -q`.
