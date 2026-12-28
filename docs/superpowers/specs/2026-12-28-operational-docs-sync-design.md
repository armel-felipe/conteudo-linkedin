# Operational Documentation Sync — Design

## Intent

Make the current operating contract clear and consistent for signal-scoped requests, editorial review retries, and recovery of blocked runs, then sync the related implementation and documentation to GitHub without bundling unrelated local work.

## Goals

- Keep `.agents/skills/run-editorial-batch/SKILL.md` as the detailed operator procedure.
- Align `AGENTS.md` and `docs/fluxo-operacao.md` with that procedure, especially the distinction between signal requests and explicit batch requests.
- Document `review_retry` as a bounded review-only retry after read-only preflight; retain the unchanged artifact and payload, use one fresh reviewer, and do not replace explicit hard failures.
- Document recovery as an explicit, confirmed, lineage-linked new run; preserve the blocked source run and require all normal gates.
- Record the final regression evidence in the existing implementation plan.
- Commit only files belonging to this runner/recovery work and the operational docs selected by the author; push a new branch rather than changing `main`.

## Non-goals

- Rewrite historical specifications, archived plans, old content, or generated research artifacts.
- Include dashboard, scheduling, unrelated editorial-quality, signal-research, or draft changes in the commit.
- Change runner behavior or editorial policy beyond the already tested retry and recovery contract.
- Create or merge a pull request unless requested.

## Approach

Update the canonical runner skill first, then add concise boundary and recovery notes to `AGENTS.md` and `docs/fluxo-operacao.md`. Preserve existing signal-request guidance and make the contract explicit without duplicating implementation detail across every document. Update the current implementation plan with the final test and review results. Stage the related runner code and tests with these docs so the pushed commit contains the behavior its documentation describes.

The alternative, auditing and rewriting every Markdown file, would mix current operating rules with historical records and unrelated in-progress work. The author selected the current operational-docs scope.

## Git and verification

Use a focused branch from the current `main` checkout, stage an explicit allowlist, run the full test suite and documentation/diff checks, commit, push the branch to `origin`, and leave all other dirty and untracked files untouched.
