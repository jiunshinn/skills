---
name: oss-triage
description: >-
  Find, verify, and rank high-merge-probability open-source issues to
  contribute to, or sanity-check a single issue diagnosis, draft comment, or
  PR plan against the real codebase. Filters out duplicate PRs, stale reports,
  and core-maintainer territory, verifies root cause in source code, and
  outputs a clean ranked table. Strictly read-only—never posts comments or
  opens PRs unless asked. Use whenever triaging open-source issues or planning
  an OSS contribution ("find good issues to contribute", "triage issues",
  "기여하기 좋은 이슈 찾아줘", "이슈 분류해줘", "오픈소스 기여", "이 이슈
  분석/댓글 타당한지 확인해줘").
---

# oss-triage — find and validate high-merge-probability OSS issues

Identify open-source issues that are genuinely reproducible, unblocked, and likely to get merged—verified against the real codebase and open PRs, not just issue titles.

Obey the repository's own agent rules (`AGENTS.md`, `CONTRIBUTING.md`, `CLAUDE.md` and similar) first; they win over this skill.

## Hard rule: strictly read-only by default

- **Never** post GitHub comments, open PRs, edit repo files, or react/label issues unless the user explicitly asks you to take that action.

## Tool names

This skill works in any agent that supports Agent Skills (Codex, Claude Code, Antigravity, OpenCode, Devin and others). It names actions, not tools:

- **Run a command**: use your shell tool (`gh`, `git`, `rg`/`grep`).
- **Fetch issues/PRs**: prefer `gh issue list`, `gh issue view`, `gh pr list`, and `gh api` over scraping HTML.

## Choose the mode

- **Mode A — Batch Issue Triage:** User gives a repo or `/issues` URL to discover and rank contribution candidates.
- **Mode B — Single Issue / Comment Validation:** User gives one specific issue URL (optionally with their own diagnosis or comment) to verify accuracy and contribution readiness.

---

## Mode A: Batch Issue Triage

### 1. Gather candidate issues & check active PRs
- Fetch open issues with `gh issue list --repo <owner/repo> --state open --limit <N> --json number,title,labels,comments,createdAt,updatedAt,author,url` (or narrow by label/package if the user specified one).
- Exclude issues that are clearly blocked, `needs-more-info` / `wait-for-triage`, vague feature requests, or large refactors.
- For every promising candidate, check for an existing open PR (`gh pr list --repo <owner/repo> --state open --search "<number>"`).
  - **Disqualify** if an active PR already fixes the issue.
  - **Keep** if someone only commented "I'll work on this" with no PR opened.

### 2. Verify against the real codebase
- Check the local checkout (on latest default branch) or read target files via `gh api` to confirm:
  - The reported code path still exists and the bug is not already fixed on `main`.
  - Whether the affected area is a **stable edge/leaf package** (high merge rate) vs. **core maintainer infrastructure** (high risk of being superseded by a maintainer's own fix unless an approach is already agreed in the issue).
  - Rough diff size and testability (single package, backward-compatible, clean test seam).

### 3. Score using high-merge criteria
Rate each surviving issue on **Fit (`High` / `Medium` / `Low`)** and **Technical Difficulty (`High` / `Medium` / `Low`)** using these signals:
- **Strong positive signals:**
  - Maintainer confirmed the bug, outlined a fix direction, requested contributions, or authored the issue themselves.
  - Clear repro steps, stack trace/logs, or suspected source location already identified.
  - Accepted bug open for a long time (maintainers want it fixed but lacked bandwidth).
  - `good first issue` / `help wanted` without `blocked` or `needs-triage`.
  - Localized to one stable edge package with a clear unit/integration test seam and no open competing PR.
- **Negative signals (downgrade or drop):**
  - Open PR already exists for the issue.
  - Core architecture/bundler/router/build-infra owned tightly by core maintainers with no agreed design.
  - Requires broad breaking API changes or cannot be reproduced/verified locally.

### 4. Output a crisp triage report
- **Drop low-fit noise:** Do not summarize issues that fail the criteria.
- **Summary table first:**

| Issue | Area / Package | Fit | Difficulty | Open PR? | Root Cause & Fix Direction |
|---|---|---|---|---|---|
| `#1234` | `pkg-name` | High | Low | None | 1-line verified mechanism + fix |

- **Deep-dive section** only for `High` (and top `Medium`) candidates: issue summary, verified source file/line, concrete fix direction, how to test locally, and any merge risk (e.g., maintainer ownership or platform test limits).

---

## Mode B: Single Issue / Comment Validation

1. Read the full issue body, all comments, and any linked/referenced PRs (`gh issue view <num> --comments`).
2. Inspect the actual source code on the latest default branch to verify the root cause independently.
3. Evaluate:
   - Is the diagnosis accurate on current `main`? Cite exact file paths and lines.
   - If the user drafted or posted a comment, is every technical claim defensible, polite, and concise? Flag any inaccuracy or missing nuance.
   - Is this worth turning into a PR right now (no competing PR, clear scope, non-core or agreed approach)?
4. If the user asks for a PR plan or PR description, structure it as:
   - **Why:** Verified root cause (not just symptom) + `Fixes #<num>`.
   - **How:** Minimal approach + what is intentionally out of scope (note backward compatibility).
   - **Test Plan:** Exact commands run + honest note of anything not run locally and why.
   - **Risk:** Direct scope assessment (e.g., "Low — isolated to one package").
