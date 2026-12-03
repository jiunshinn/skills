---
name: eval-repo
description: >-
  Deeply evaluate an external GitHub repository, developer tool, plugin, or
  agent skill by auditing its real source code (not README hype), checking
  maintenance, security/ToS risks, and hidden overhead, and giving a clear
  Adopt / Borrow pattern / Watch / Skip verdict. Strictly read-only—never
  installs or modifies the local environment during evaluation. Use whenever
  the user shares a repo or tool URL and asks to review, research, or evaluate
  it ("review this project", "is this actually good?", "deep research this
  repo", "이 프로젝트 어때?", "이 툴 조사해줘", "이 스킬 진짜 동작해?",
  "레포 분석해줘").
---

# eval-repo — read-only deep evaluation of an external repo, tool, or skill

Judge external repositories and tools by reading their real code, not their marketing README.

Obey the repository's own agent rules (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and similar) first; they win over this skill.

## Hard rule: strictly read-only

- **Never install** the evaluated tool, plugin, MCP server, or skill onto the user's machine during evaluation unless the user explicitly asks to install it *after* seeing the report.
- Never run `npm i -g`, `brew install`, `curl | sh`, or modify `~/.claude`, `~/.codex`, `~/.config`, or `~/.agents` while evaluating.
- Inspect via `gh api` or a temporary shallow clone (`git clone --depth 1 <url> /tmp/eval-<name>`), and remove the temp clone when done.

## Tool names

This skill works in any agent that supports Agent Skills (Codex, Claude Code, Antigravity, OpenCode, Devin and others). It names actions, not tools:

- **Run a command**: use your shell tool (`gh`, `git`, `rg`/`grep`, file reads).
- **Search the web**: use your agent's web search or fetch tool only when the project has no public source or you need external ecosystem/ToS context.

## Flow

1. Snapshot metadata -> 2. Audit real source -> 3. Check hidden costs & risks -> 4. Compare against user's stack -> 5. Verdict & report -> 6. Clean up

### 1. Snapshot project health & surface
- Fetch repo metadata (stars, license, last push, commit cadence, open issues/PRs, release history, contributors) via `gh repo view` / `gh api`.
- Read the README quickly only to collect the project's **claims** to verify against source code.

### 2. Audit the actual implementation
- Inspect the directory layout, manifest (`package.json`, `Cargo.toml`, `pyproject.toml`, `SKILL.md`, etc.), core entry points, and tests.
- **Verify every major claim against code:** cite specific file paths and symbols (`src/...`) showing whether each feature is real, partial, stubbed, or thin prompt/API glue.
- Check test coverage and code quality: does it have real tests, error handling, and clean boundaries, or is it fragile vibe-coded glue?
- For **AI tools, agent harnesses, plugins, or skills**, specifically inspect:
  - System prompts, injected rules, hooks, and hidden extra LLM calls (token/context overhead vs. using the base agent directly).
  - Whether it duplicates built-in capabilities of the user's current harness.

### 3. Check risks, limits & hidden costs
- **Security & permissions:** arbitrary shell execution, credential/keychain access, network exfiltration, telemetry, or dangerous defaults.
- **ToS & licensing:** subscription/API terms-of-service risks, restrictive licenses, or code provenance concerns.
- **Platform & lock-in:** OS support (macOS/Linux/Windows/mobile), vendor/model lock-in, maintenance bus factor.

### 4. Compare against the user's actual context
- If the user mentioned their current setup, a competing tool, or a local project/PRD, compare concretely:
  - What does this solve meaningfully better than their current workflow?
  - What overlaps, conflicts, or adds unnecessary complexity?

### 5. Deliver a concise, opinionated report
Lead with the verdict—no fluff:

1. **Verdict:** **Adopt** / **Borrow pattern only** / **Watch** / **Skip** — 1–2 sentences explaining why.
2. **Real vs. Hype:** Claims verified or disproved with exact file/symbol citations.
3. **Architecture & Worth-Stealing Ideas:** What the codebase actually does well (even if the verdict is Skip).
4. **Risks & Hidden Costs:** Maintenance, token/context bloat, security/ToS, platform gaps.
5. **Comparison / Recommendation:** Concrete next step (leave installation/adoption to the user's go-ahead).

### 6. Clean up
- Delete any temporary `/tmp/eval-*` clone you created. Confirm no global configs or project files were modified.
