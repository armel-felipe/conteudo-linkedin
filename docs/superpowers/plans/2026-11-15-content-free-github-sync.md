# Content-Free GitHub Sync Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Synchronize the current project to public `origin/main` without publishing files under `/content`, while preserving them locally and keeping the directory structure in Git.

**Architecture:** Preserve the current local `main` with a backup branch, then consolidate the unpublished local delta onto `origin/main` as a new fast-forward commit. Remove `/content` files from the published tree, add ignore rules and `.gitkeep` files, and push without rewriting remote history.

**Tech Stack:** Git, GitHub remote `origin`, `.gitignore`.

## Global Constraints

- Do not force-push or rewrite history already published on GitHub.
- Preserve all current files under `/content` on disk.
- Publish no files under `/content` except `.gitkeep` placeholders.
- Include all current pending changes and new files outside `/content`.
- Do not stage ignored credentials or unrelated ignored files.
- Verify the candidate commit and fast-forward relationship before pushing.

---

## File Structure

- `.gitignore` — ignores all files under `/content` while allowing the keepers.
- `content/.gitkeep` — preserves the root directory.
- `content/drafts/.gitkeep` — preserves drafts directory.
- `content/arquived/.gitkeep` — preserves archived directory.
- `content/approved/.gitkeep` — preserves approved directory.
- `content/published/.gitkeep` — preserves published directory.
- All existing pending files outside `/content` — included as authorized by the user.
- `docs/superpowers/specs/2026-11-15-content-free-github-sync-design.md` — already committed locally; included in the new synchronized snapshot.

### Task 1: Preserve the current branch and verify the starting state

**Files:** Git refs only; no working-tree files.

- [ ] Confirm the index has no staged user changes:

```bash
git diff --cached --quiet
```

Expected: exit code `0`.

- [ ] Create a local backup ref for current `main`:

```bash
git branch backup/pre-content-filter-20261115 main
```

Expected: branch points to the current `main` commit, preserving all 30 unpublished commits.

- [ ] Confirm the backup points to the starting commit:

```bash
git rev-parse backup/pre-content-filter-20261115
git rev-parse main
```

Expected: identical commit IDs.

### Task 2: Reset the unpublished branch base while preserving its snapshot

**Files:** Git ref and index only; do not delete working-tree files.

- [ ] Move `main` to `origin/main` while keeping the current index and working tree:

```bash
git reset --soft origin/main
```

Expected: `main` is based at `origin/main`; local files and the staged snapshot remain present. The backup branch retains the old history.

- [ ] Confirm the branch base:

```bash
git merge-base --is-ancestor origin/main main
```

Expected: exit code `0`.

### Task 3: Ignore content files and retain directory placeholders

**Files:**
- Modify: `.gitignore`
- Create: `content/.gitkeep`
- Create: `content/drafts/.gitkeep`
- Create: `content/arquived/.gitkeep`
- Create: `content/approved/.gitkeep`
- Create: `content/published/.gitkeep`

- [ ] Add these rules to `.gitignore`:

```gitignore
# Conteúdo editorial local; apenas os diretórios são versionados
/content/**
!/content/
!/content/.gitkeep
!/content/drafts/
!/content/drafts/.gitkeep
!/content/arquived/
!/content/arquived/.gitkeep
!/content/approved/
!/content/approved/.gitkeep
!/content/published/
!/content/published/.gitkeep
```

- [ ] Create empty `.gitkeep` files at the five exact paths listed above.

- [ ] Remove `/content` entries from the index without deleting local files:

```bash
git rm -r --cached -f --ignore-unmatch content
```

Expected: Git reports index removals; every local content file remains on disk.

- [ ] Stage the authorized snapshot:

```bash
git add -A
```

Expected: pending files outside `/content` are staged; under `/content`, only `.gitkeep` files are staged.

### Task 4: Verify and commit the synchronized snapshot

**Files:** The complete authorized snapshot from the current checkout.

- [ ] Verify no staged path under `/content` is other than a `.gitkeep`:

```bash
git ls-files content | awk '
  /^content\// && $0 !~ /^content\/(.+\/)?\.gitkeep$/ { print; bad=1 }
  END { exit bad }
'
```

Expected: no output and exit code `0`.

- [ ] Verify all content paths are ignored except keepers:

```bash
git check-ignore -v content/backlog.md content/drafts/example.md content/published/example.md
```

Expected: each example is ignored by the new `/content/**` rule.

- [ ] Check patch whitespace and review staged file summary:

```bash
git diff --cached --check -- . ':!research/**'
git diff --cached --stat
```

Expected: no whitespace errors outside `research/`; research source captures and briefs remain byte-for-byte unchanged. Summary contains no content files except the `.gitkeep` placeholders.

- [ ] Commit the snapshot:

```bash
git commit -m "chore: sync project without local content"
```

Expected: one new commit on `main`, with `origin/main` as an ancestor.

### Task 5: Push and verify GitHub state

**Files:** Remote `origin/main`.

- [ ] Re-run the content path check against the commit:

```bash
git ls-tree -r --name-only HEAD -- content/ | awk '
  /^content\// && $0 !~ /^content\/(.+\/)?\.gitkeep$/ { print; bad=1 }
  END { exit bad }
'
```

Expected: no output and exit code `0`.

- [ ] Verify fast-forward eligibility:

```bash
git merge-base --is-ancestor origin/main HEAD
```

Expected: exit code `0`.

- [ ] Push without force:

```bash
git push origin main
```

Expected: `main` advances on GitHub; no force option is used.

- [ ] Fetch and verify both refs and the final status:

```bash
git fetch origin
git status --short --branch
git rev-parse HEAD
git rev-parse origin/main
```

Expected: local `main` and `origin/main` resolve to the same commit. Local `/content` files remain on disk and are ignored.
