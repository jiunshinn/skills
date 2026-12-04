# skills

Portable agent skills in the open [Agent Skills](https://agentskills.io) format (`SKILL.md` + scripts + references).
They work in any agent that supports the format: **Codex, Claude Code, Antigravity, OpenCode, Devin** and others.

| Skill | What it does |
|---|---|
| [`open-pr`](open-pr/SKILL.md) | Opens a pull request with real screenshots or a short recording of the changed screens (Android emulator, iOS simulator, web). Verifies every capture, previews the body with GitHub's renderer, asks for confirmation, then runs `gh pr create --attach`. |
| [`open-pr-setup`](open-pr-setup/SKILL.md) | Inspects a repository and writes the project profile `.agents/open-pr.md` that `open-pr` reads: base branch, PR format, verify commands, build and capture commands, pitfalls. |
| [`repro-fix`](repro-fix/SKILL.md) | Reproduces bugs on the real compiled and running app before editing, proves the root cause, writes a failing behavior test first (red → green), applies the smallest proven fix, and re-verifies both the fix and its trade-offs live. |
| [`eval-repo`](eval-repo/SKILL.md) | Strictly read-only deep audit of an external GitHub repo, tool, or skill: verifies README claims against real source code, checks maintenance, security/ToS risks, and hidden token/context overhead, and gives an Adopt / Borrow pattern / Watch / Skip verdict. Never installs or runs the evaluated code. |
| [`oss-triage`](oss-triage/SKILL.md) | Finds, verifies against source code, and ranks high-merge-probability open-source issues (filtering duplicate PRs and core-maintainer traps), or sanity-checks a single issue diagnosis and draft comment. |
| [`swarm-orchestrator`](swarm-orchestrator/SKILL.md) | Splits one big job into many independent tasks and runs a worker per task across CLIs (opencode, codex, claude, agy, or native subagents) with cheap models. Canary-tests every runner, falls back across providers on auth, quota and rate-limit errors, sends follow-up and verification waves, and merges the results into one verified answer. |

## Install

```bash
git clone https://github.com/jiunshinn/skills.git
./skills/install.sh <your-repo>     # one project
./skills/install.sh --global        # all projects for your user
```

The script copies each skill to `.agents/skills/<name>/` and links `.claude/skills/<name>` to it.
It never overwrites a folder that it did not install.
`--skill open-pr-setup` also installs `open-pr`, because the setup skill reads its profile template from there.

Or use the [skills CLI](https://github.com/vercel-labs/skills): `npx skills add jiunshinn/skills`.

### Where each agent looks

| Agent | Project | User (global) |
|---|---|---|
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Antigravity | `.agents/skills/` (old: `.agent/skills/`) | see your version's docs (`~/.gemini/antigravity…/skills/`) |
| OpenCode | `.opencode/skills/`, `.agents/skills/`, `.claude/skills/` | `~/.config/opencode/skills/` and compatible folders |
| Devin | `.agents/skills/` (committed to the repo) | — (Devin CLI: `~/.config/cognition/skills/`) |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |

`install.sh` covers every row's project path with two folders. For a global path that the script does not cover, copy or link the skill folder there by hand.

**Devin** runs in the cloud and reads skills from the repository. Install into the project and commit `.agents/skills/` and `.agents/open-pr.md`.

## Use

1. In the target repository, ask your agent: "set up open-pr for this repo". The setup skill writes `.agents/open-pr.md`. All agents share this one profile.
2. Review the profile. Commit it if the team shares it.
3. On a feature branch, ask: "open a PR" (in Codex you can also type `$open-pr`). The agent captures the changed screens, shows the draft, and waits for your confirmation before it pushes.
4. When fixing a bug, ask: "reproduce and fix this bug" (or invoke `repro-fix` / `$repro-fix`). The agent compiles and reproduces it on the real surface first, writes a failing behavior test, fixes the minimal root cause, and re-verifies live.
5. When evaluating an external tool or repo, paste the URL and ask: "review this project" (or invoke `eval-repo` / `$eval-repo`). The agent audits the real source read-only and returns an Adopt / Borrow pattern / Watch / Skip verdict without installing or running anything.
6. When looking for OSS issues to contribute to, share the repo or `/issues` URL and ask: "triage good issues to contribute" (or invoke `oss-triage` / `$oss-triage`). The agent checks open PRs and source code before ranking candidates.
7. For work that needs many agents at once (wide research, comparing many options, sharded code review, claim checks), ask: "spawn 50 agents to research this" (or invoke `swarm-orchestrator` / `$swarm-orchestrator`). The agent writes one brief per worker, canary-tests each runner, runs the swarm, and checks the claims the final answer depends on.

## Requirements

- `gh` 2.99.0 or later (for `--attach`), authenticated
- Node.js 18.3 or later
- An agent that can view images, to verify captures (if it cannot, you check the captures yourself)
- Per platform: Android SDK (`adb`), Xcode on macOS (`xcrun simctl`), or Playwright for web. Cloud agents such as Devin usually cannot run the iOS simulator.
- `ffmpeg` and `ffprobe` to check video frames
- For `swarm-orchestrator`: Python 3 (standard library only) and at least one worker CLI with a working model provider

## License

MIT
