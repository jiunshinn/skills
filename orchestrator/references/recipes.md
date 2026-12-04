# Recipes

One section per kind of swarm. Each names its template in `templates/`, how to
split the work, the `validate` mode for `runners.json`, and how to combine the
results. Read only the section you need.

## Contents
- Research / idea scan
- Option comparison
- Code review or audit (sharded)
- Verification wave
- Parallel edits

---

## Research / idea scan

"Find something great to build on X", "what's missing in Y", market or gap scans.

- **Split**: N lenses (user segments, workflows, adjacent domains, platforms,
  business models, one contrarian, one "graveyard: what was tried and died",
  one wild card). Write them yourself in one pass so they do not overlap;
  overlap fakes convergence. `tasks.json`: `[{"id": "001", "lens": "…"}]`.
- **Rubric**: `rubric.json`, e.g. novelty, pain, demand evidence, feasibility,
  virality, scale 10. Add `"meaning"` per criterion; it goes into the brief.
- **Template**: `templates/research.md`. **validate**: `items`.
- **Combine**:
  1. `scripts/aggregate.py --run-dir RUN_DIR` → `data.json`, `digest.md`
     (one line per lens). Fix its `PROBLEM` lines.
  2. Group the best items into themes: about N/3, between 3 and 18. Count
     agents per theme. Convergence from unrelated lenses is the main signal.
  3. Verify (see "Verification wave"). The check that kills the most ideas is
     "does the biggest incumbent already do this?": read its docs and
     changelog, not only its star count.
  4. Treat scores as weak. Different models self-score differently; the
     adjusted score helps only with 2+ models that each wrote 3+ reports.
- **Deliver**: the pick, the evidence, the cheap test to run before building.
  Build the HTML report only if the user wants something visual or shareable
  (`references/report-schema.md`).

## Option comparison

"Which X should we use", vendor or library choice.

- **Split**: one worker per option, plus one contrarian ("should we buy
  hosted instead / do nothing?"). Same rubric for all options. `tasks.json`:
  `[{"id": "001", "option": "GlitchTip"}]`.
- **Template**: `templates/compare.md`. **validate**: `items`.
- **Combine**: an option × criteria table with the deciding facts (license,
  price, resources, last release) in the reply. Verify the facts that decide
  the pick. Scores matter less than the user's constraints; say which
  constraint decides it.

## Code review or audit (sharded)

Large codebase review, security audit, "find bugs in every module".

- **Split**: by area with clear ownership (directory, module, or layer) so two
  workers do not review the same code. `tasks.json`:
  `[{"id": "001", "area": "src/server/", "focus": "auth bypass, injection"}]`.
- **Runner cwd**: the repository (workers must read it). The brief forbids
  edits; for real isolation, point cwd at a fresh worktree or a copy.
- **Template**: `templates/review.md`. **validate**: `block`.
- **Combine**: collect all `findings`, drop duplicates, and sort by severity.
  Then check every finding you report yourself, or send it out in a
  verification wave. Cheap models report many plausible false bugs; an
  unverified list costs the user more than it saves.

## Verification wave

Use it after any research swarm, or alone for a list of claims.

- **Split**: one claim per task, phrased so it can be true or false: "Project
  P is archived", "GoReleaser has no Bun builder". `tasks.json`:
  `[{"id": "001", "claim": "…", "source": "worker #004"}]`.
- **Runners**: a different model family from the one that made the claims,
  where possible. Shared blind spots repeat within a family.
- **Template**: `templates/verify.md`. **validate**: `block`.
- **Combine**: `false` verdicts change the result; drop or fix what rested on
  them. Check the claims your final answer depends on yourself as well. For
  repo facts, `scripts/check_repos.py owner/repo npm:pkg` is faster than a
  worker.
- For a handful of claims, check them yourself; a wave pays off at ~10+.

## Parallel edits

Independent changes across many files or repos (migrations, codemods that need
judgment, one fix per package).

- **Split**: one task per independent unit. Two workers must never touch the
  same file. If tasks share an interface, do the interface first, alone.
- **Isolation**: create one git worktree per task before launch and give
  `tasks.json` a `cwd` per task:
  `git worktree add -b swarm/001 RUN_DIR/wt/001` then
  `[{"id": "001", "task": "…", "check": "bun test path", "cwd": "RUN_DIR/wt/001"}]`.
- **Template**: `templates/edit.md`. **validate**: `block`.
- **Runners**: give workers write and shell permission only inside their
  worktree (`codex exec -s workspace-write`, `opencode run --auto` with cwd).
- **Combine**: review each worktree's diff yourself, run the checks again,
  and merge only what passes. Do not merge a branch you did not read. Remove
  the worktrees when done.
