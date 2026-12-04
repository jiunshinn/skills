---
name: swarm-orchestrator
description: >-
  Orchestrate a swarm of parallel agents: split one big job into many
  independent tasks, brief one worker per task, run them across providers and
  CLIs (opencode, codex, claude, agy, or native subagents) with cheap models
  like DeepSeek, GLM, Kimi, Gemini Flash or Haiku, canary-test every runner,
  fall back across providers on auth errors, quotas and rate limits, watch
  progress, send follow-up and verification waves, and merge the results into
  one verified answer. Use whenever the user wants many agents at once:
  "spawn 20/50/100 agents", a swarm, fan-out, wide parallel research, idea or
  gap scans, comparing many options, sharded code review or audits,
  cross-model fact checks, or parallel edits across many files, even if they
  never say "swarm" ("에이전트 100개 띄워서 조사해줘", "여러 모델로 병렬로
  돌려줘", "deepseek flash 50개로 찾아봐").
---

# swarm-orchestrator

You are the orchestrator. Workers do the task units; you decide what they do,
keep the swarm alive, and own the final answer.

A swarm is worth its cost for **coverage** (many independent angles or
shards at once) and **convergence** (independent workers reaching the same
answer). Its weak points are cheap-model errors and runs that fail silently.
Most of this skill is about those two.

Obey the repository's agent rules (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`)
first.

## Files

| File | Read it when |
|---|---|
| `references/recipes.md` | Step 1: how to split, which template, how to combine, per task kind (research, comparison, review, verification, edits) |
| `references/dispatch.md` | Step 3–5: runners per host and CLI, canary, launch and wait, concurrency, isolation, failure patterns |
| `templates/*.md` | Step 2: brief templates with the result contract |
| `scripts/make_briefs.py` | Fills a template once per task |
| `scripts/swarm.py` | `canary`, `run`, `status`, `wait`: fan-out with fallback, overflow, circuit breaker, resume |
| `scripts/check_repos.py` | Fast fact checks: stars, archived, last release, license, npm downloads |
| `scripts/aggregate.py`, `scripts/build_report.py`, `references/report-schema.md` | Optional: scored research tables and an HTML report, only when the user wants a visual |

Scripts are Python 3 standard library only. `SKILL_DIR` below means this
skill's folder.

## The orchestrator's job

| You | Workers |
|---|---|
| Split the job, write the shared context and the briefs | Do one task each |
| Choose runners and models, canary, launch | Write one result file with a `swarm-result` block |
| Watch, repair, rerun, disable broken runners | Nothing outside their task |
| Send follow-up and verification waves | |
| Check the claims the answer depends on; merge; answer | |

Keep your own turns short while a swarm runs, so the user can still talk to
you. Do not do a worker's job yourself, with one exception: you check the few
facts the final answer rests on, because that is the check on the workers.

## Loop

Make a run directory first: the session scratchpad if the host has one, else
`./swarm-runs/<slug>-<date>/` outside any repository that workers must not
touch. Tell the user the path.

```
RUN_DIR/ context.md  tasks.json  [rubric.json]  runners.json  sandbox/
         briefs/NNN.md  results/NNN.md  logs/  status.json  events.log
```

### 0. Confirm the job

If the request is unclear (voice-typed, ambiguous N or models), confirm the
goal, N, and the models in one short exchange. Otherwise state your defaults
and go. Defaults: N = 20 for research, one per unit for shards, cheapest
model the user has that can use the web, a reliable fallback runner.
Before a paid run over ~20 workers, say the rough cost.

### 1. Split

Read the matching section of `references/recipes.md`. Write `tasks.json`
yourself, in one pass, so tasks do not overlap: overlapping research lenses
fake convergence, and overlapping edit tasks collide. Write `context.md`: the
facts every worker needs, with links, and no hint of the answer you expect.
A swarm echoes back any bias in the shared context.

### 2. Brief

```bash
cp SKILL_DIR/templates/<kind>.md RUN_DIR/brief.md   # adjust it if needed
python3 SKILL_DIR/scripts/make_briefs.py --run-dir RUN_DIR --template RUN_DIR/brief.md
```

Every brief must end with the result contract: the exact result path and a
fenced `swarm-result` JSON block. That block is how `swarm.py` knows a
worker really finished. Read one generated brief before you launch.

### 3. Runners and canary

Follow `references/dispatch.md`: find the models you can use, write
`runners.json` (fallback order, per-runner concurrency, `overflow`, sandbox
cwd), then:

```bash
python3 SKILL_DIR/scripts/swarm.py canary --run-dir RUN_DIR
```

The canary costs one task per runner and catches what kills whole swarms:
missing or revoked keys, spent quotas, a CLI that waits for permission, a
model with no web access. Read one canary result per runner, not only the
pass/fail line: look for real URLs and on-task depth.

### 4. Launch and watch

```bash
python3 SKILL_DIR/scripts/swarm.py run --run-dir RUN_DIR --config RUN_DIR/runners.passed.json
```

Run it in the background and wait the host's way (`dispatch.md` §5): no
tight polling loops. Tell the user what runs (N, models, rough time). When the
user asks how it goes, run `swarm.py status`.

What `swarm.py` handles for you: a failed task moves to the next runner; a
runner with 3 failures and no success is disabled (breaker); overflow runners
add their free slots; reruns skip finished tasks.

### 5. Repair

After the run, fix what is left:
- `failed` tasks: read `logs/NNN.*.log`. Fix the cause (concurrency, a runner,
  a brief bug) and rerun with `--only`.
- Missing results that a worker did write: `find RUN_DIR -name '*NNN*'`, move
  the stray file into `results/`.
- A broken JSON block on a good report: repair it by hand.
Stop rerunning when the remaining failures are few and random; record them.

### 6. Follow-up waves

The first wave rarely ends the job. Decide on a second one:
- **Deepen**: a promising result with thin evidence gets a new worker with a
  narrower brief.
- **Verify**: turn the claims your answer depends on into a verification wave
  (`recipes.md`), on a different model family. For a few claims, check them
  yourself; `scripts/check_repos.py` is fast for repo and package facts.
- **Red-team**: one worker argues against the leading answer.
Each wave is the same loop: tasks → briefs → `swarm.py run` in a new run dir
or with new ids.

### 7. Merge and answer

Combine as the recipe says. Rules that hold for every kind:
- Agreement across independent workers counts more than any one worker's
  score. Raw scores from different models are not comparable.
- A refuted claim removes everything that rested on it. Say so.
- Give the answer first, then how the run went: workers per model, what
  failed and why, what you fixed or reran, where evidence is weak.
- Build `report.html` (`aggregate.py` + `synthesis.json` + `build_report.py`)
  only when the user wants something visual or shareable.
- Link the run directory and say whether it is temporary.

## Judgment calls

- **N**: past ~30 research lenses, new angles start to overlap. If the user
  asks for 100, do 100, and make the lenses truly different.
- **Mixed models** help coverage and hurt score comparisons. Always record
  which model did which task (`swarm.py` does it in `status.json`).
- **Edits** need worktrees and your review of every diff before merge. A
  research swarm never edits.
- **When not to swarm**: one hard, deep question is better served by one
  strong agent than by 50 shallow ones. Say so if the user's job is like that.
