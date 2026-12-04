# Dispatch: runners, canary, launch, watch

## Contents
1. Native subagents or CLI runners
2. Find the models you can use
3. runners.json and CLI templates
4. Canary
5. Launch and wait, per host
6. Concurrency, quota, overflow
7. Isolation
8. Failure patterns seen in real runs

## 1. Native subagents or CLI runners

| Situation | Use |
|---|---|
| ≤ ~10 workers on your own model, host has a subagent tool | Native subagents |
| The user names other or cheaper models (DeepSeek, GLM, Kimi, Gemini Flash, Haiku…) | CLI runners via `swarm.py` |
| More than ~10 workers | CLI runners: native tools cap parallelism and each result lands in your context |
| Mixed: a few strong workers + many cheap ones | Both; native for the strong, `swarm.py` for the cheap |

Native subagents, per host. Send each its brief file's text verbatim, all in
one turn:
- **Claude Code**: `Agent` (`general-purpose`), one call per brief.
- **T3 Code**: `Agent` for your own provider; `delegate_task` for another
  provider or model (call `orchestrator_capabilities` first). Follow each
  task's `next`; do not poll.
- **Codex**: `spawn_agent` per brief, then wait.
- **OpenCode**: the `task` tool, one subagent per brief.
- **Antigravity**: the built-in `swarm` skill is for collaborating workers on
  one board, and is quota-heavy. For many independent workers, use
  `swarm.py` with `agy -p` or another CLI.

Native workers write the same result files, so `swarm.py status` does not
track them, but `aggregate.py` and your review steps work the same.

## 2. Find the models you can use

```bash
opencode models | grep -iE 'flash|haiku|mini|glm|kimi|deepseek'
ollama list
codex --help; claude --help; agy --help   # flags change between versions
```

Pick 2–3 runners from different providers, cheapest the user accepts first,
a reliable one last as the final fallback.

## 3. runners.json and CLI templates

```json
{"timeout_s": 1200, "validate": "block", "breaker": 3, "runners": [
 {"name": "ds-ollama", "label": "DeepSeek V4.1 Flash (Ollama)",
  "cmd": ["opencode", "run", "--archived", "-m", "ollama/deepseek-v4.1-flash:cloud", "--auto", "{prompt}"],
  "concurrency": 2, "cwd": "RUN_DIR/sandbox"},
 {"name": "ds-free", "label": "DeepSeek V4.1 Flash (OpenCode)",
  "cmd": ["opencode", "run", "--archived", "-m", "opencode/deepseek-v4.1-flash-free", "--auto", "{prompt}"],
  "concurrency": 3, "overflow": true, "cwd": "RUN_DIR/sandbox"},
 {"name": "codex", "label": "Codex",
  "cmd": ["codex", "exec", "--skip-git-repo-check", "-s", "workspace-write", "-"], "stdin": true,
  "concurrency": 4, "cwd": "RUN_DIR"},
 {"name": "haiku", "label": "Claude Haiku",
  "cmd": ["claude", "-p", "--model", "haiku", "--permission-mode", "acceptEdits",
          "--allowedTools", "WebSearch,WebFetch,Read,Write", "{prompt}"], "concurrency": 6, "cwd": "RUN_DIR/sandbox"},
 {"name": "agy", "label": "Antigravity",
  "cmd": ["agy", "-p", "--mode", "accept-edits", "{prompt}"], "concurrency": 3, "cwd": "RUN_DIR/sandbox"}
]}
```

- Workers must write their result file and use the web **without a human
  approving each step**. A worker that asks for permission hangs until the
  timeout. Allow only what the brief needs.
- `opencode run --archived` keeps swarm sessions out of the user's session list.
- Codex `workspace-write` writes only inside its cwd; set cwd so the
  `results/` folder is inside it.

## 4. Canary

```bash
python3 SKILL_DIR/scripts/swarm.py canary --run-dir RUN_DIR
```

Runs one task per runner, all runners in parallel, no fallback. It writes
`runners.passed.json` with only the runners that passed; launch with that file.
Canary results count, so the main run skips them.

Read one canary result per runner before the full launch:
- The file is at the right path and the block parses (the script checks this).
- **Real URLs** in the evidence, not only `"web_access": true`. Some workers
  lose web search (e.g. HTTP 402) but still fetch pages; some have nothing.
- The content is on-task and has the depth you need.

`--dry-run` prints the commands and writes no state.

## 5. Launch and wait, per host

```bash
python3 SKILL_DIR/scripts/swarm.py run --run-dir RUN_DIR --config RUN_DIR/runners.passed.json
python3 SKILL_DIR/scripts/swarm.py status --run-dir RUN_DIR    # any time
python3 SKILL_DIR/scripts/swarm.py wait --run-dir RUN_DIR --timeout 3600
```

Start `run` in the background, then wait without a busy loop:
- **Claude Code / T3 Code**: Bash with `run_in_background: true`; you are
  notified when it exits (T3: `t3_background_wait` on its task id). While it
  runs, answer the user; check `status` only when asked or when you resume.
- **Codex / OpenCode / Antigravity**: start it with `nohup … &`, then run
  `swarm.py wait` in the foreground (prints only when counts change).

`run` is resumable: rerun it and it skips valid results and retries the rest
on every runner. `--only 004,007` reruns specific tasks. `--skip-runner name`
drops a runner without editing the config.

## 6. Concurrency, quota, overflow

- Local runtimes (Ollama, LM Studio) and free tiers fail under load. Start at
  2–3 per runner; cloud APIs usually take 4–10.
- Check quotas first. A daily or weekly cap that runs out mid-run fails
  every remaining task on that runner (the breaker then disables it).
- Without `overflow`, later runners only take tasks that failed earlier ones,
  so concurrency 2 + 3 still means 2 at a time. Set `"overflow": true` on a
  runner to pool its free slots. Use `max_tasks` to give a runner a fixed
  share (e.g. 50/50 to compare two models).
- Rate limits look like fast failures with 429 / "rate limit" / "too many
  requests" in `logs/`. Lower `concurrency` and rerun.

## 7. Isolation

- Research and review workers: cwd = an empty `RUN_DIR/sandbox`, unless they
  must read a repository. The brief forbids edits; cwd is the real guard.
- A sandbox cwd does **not** isolate the worker from the CLI's global config:
  plugins, MCP servers, and rules from `~/.config/opencode`, `~/.codex`,
  `~/.claude` still load. If a global plugin is heavy or has side effects,
  disable it for the swarm (env var or a separate config) or accept it.
- Edit workers: one git worktree per task (`recipes.md` → Parallel edits).

## 8. Failure patterns seen in real runs

| What happened | Cause | Guard |
|---|---|---|
| All 100 workers stopped at once | Missing API key | Canary first |
| 68 of 100 failed on Ollama | Too many parallel requests | Per-runner `concurrency` |
| A provider could not be used | Weekly quota spent | Check quota; fallback runner; breaker |
| 9 of 18 failed on one provider | Rate limits | Lower concurrency; fallback |
| A key that `auth list` shows as stored was rejected | Stale or revoked key | Canary; drop the runner via `runners.passed.json` |
| CLI exited 0 but wrote nothing | Auth or tool error printed as normal output | Success = valid result file |
| A result was missing | Worker wrote to a misspelled folder | `find RUN_DIR -name '*NNN*'`, move it |
| One model scored nearly everything 42–45/50, another 30–36 | Self-scoring bias | Do not rank on raw scores across models |
| The top idea already existed (GoReleaser had a Bun builder) | Worker said the incumbent "is Go-only" without reading its docs | Verify the incumbent's docs |
| "Project X is archived" was false | Hallucination | Verify load-bearing claims |
