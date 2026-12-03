---
name: repro-fix
description: >-
  Reproduces bugs on the real compiled and running app before fixing them,
  proves the root cause, locks it down with a failing behavior test first
  (red to green), applies the smallest proven fix, and re-verifies both the
  fix and its trade-offs on the running app. Use whenever investigating or
  fixing a bug, regression, crash, UI glitch, flaky test, or runtime error
  ("reproduce and fix", "find the root cause", "debug this", "재현해서 고쳐줘",
  "원인 찾아줘", "버그 수정해줘") across web, mobile (iOS/Android), desktop,
  CLI, or backend projects.
---

# repro-fix — reproduce on the real surface, test first, then fix

Fix bugs with proof from the real surface—never from static reading or mocks alone when the real surface is reachable. A fix that you did not see work on the real surface is a guess.

The **real surface** is the compiled, running app where the symptom shows: a real browser, an iOS Simulator, an Android Emulator, a desktop app, a CLI, or a local server. This skill uses that one term for all of them.

Obey the repository's own agent rules (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and similar) first; they win over this skill.

## Tool names

This skill works in any agent that supports Agent Skills (Codex, Claude Code, Antigravity, OpenCode, Devin and others). It names actions, not tools:

- **Ask the user**: use your agent's question tool if it has one; otherwise ask in a message and wait.
- **Run a command**: use your shell tool.
- **Inspect a screenshot or recording**: use your agent's image viewer when verifying UI bugs.

## Safety rules for every step

These rules apply from the first build to the final cleanup.

- **Pin device targets explicitly:** Pass `adb -s <emulator-serial>` or a specific iOS Simulator UDID in every device command. An unpinned command goes to the default device, which can be the user's physical phone or tablet. Use real hardware only when the user explicitly asks for it.
- **Never hang on stdin:** Pass non-interactive flags, `< /dev/null`, or explicit timeouts. A command that waits for input (bare `cat`, interactive `sudo`, a confirmation prompt) blocks the run with no output.
- **Avoid machine overload & noise:** Do not run heavy builds (`xcodebuild`, `gradle`, `swift test`, full bundler builds) at the same time; they compete for CPU and memory and change the timing you are trying to observe. Use headless/muted modes (e.g., dummy audio driver for games/media). Clean build caches with the build tool (`./gradlew clean`, `xcodebuild clean`, `swift package clean`), not blind `rm`.
- **Keep secrets out of logs:** Redact tokens, keys, and credentials as `<REDACTED>`. Logs and reports often get pasted into issues and PRs.

## Flow

1. Reproduce on the real surface -> 2. Prove root cause -> 3. Write failing test (Red) -> 4. Smallest proven fix (Green) -> 5. Re-verify on the real surface + trade-off -> 6. Clean up & report

### 1. Reproduce on the real surface first
- Build/compile the real target and run it on the real surface.
- Capture concrete failing evidence (exact command, log line, exit code, HTTP response, or screenshot/DOM state) **before** editing production code. This evidence is the baseline: Step 5 runs the same check to prove that the fix changed the result.
- If the repo already has a launch/verify script or test suite, use it instead of inventing a new harness.
- Once confirmed on the real surface, you may tighten the inner loop to a lower layer (CLI, API, or test runner) for fast iteration, then return to the real surface in Step 5.
- **Flaky tests and intermittent bugs:** One run proves nothing. Run the test or repro in a loop and record the failure rate (for example, 7 failures in 50 runs); if it fails fewer than about 3 times, raise the count. Where you can, force the bad timing or order (fixed seed, injected delay, controlled clock) so it fails every time. Otherwise use the same loop as the Red check in Step 3 and the Green check in Step 4: Green means zero failures in the same number of runs.
- **Cannot reproduce:** Do not guess a fix from the code, because a fix without a repro cannot be verified. Report the exact commands, builds, inputs, and environments you tried. Ask the user for the missing condition (data, account, OS/browser version, build flavor, or steps). If a human-only step blocks you (login, secrets, hardware), follow "Escalating Human-Only Steps" below.

### 2. Prove the root cause
- Inspect the code path and runtime output until you can state the exact mechanism causing the symptom.
- For subtle, timing, or multi-factor bugs:
  - Add temporary logs tagged `[REPRO-DEBUG]` to observe real state/timing at runtime. The tag lets you find and remove every one of them later.
  - Perform a single-variable check (toggle or isolate the suspected cause) so you confirm it drives the symptom instead of guessing.
- **Diagnosis-only exit:** If the user asked only to investigate or explain the bug ("don't edit code", "find the cause first", "코드는 수정하지 마"), do not change production code. Remove every `[REPRO-DEBUG]` log and do the cleanup in Step 6, so `git diff` shows no change from you. Then report items 1, 2, and 5 of the Step 6 report, and stop.

### 3. Write a failing behavior test first (Red)
- Add a regression test at the **public seam** (API, CLI, component/screen behavior, or service boundary) asserting observable behavior—not private internals. A test on internals breaks on every refactor and can pass while the user-visible bug remains.
- Name the test as a specification of the expected behavior (e.g., `returns 404 when the order does not exist`, not `test order bug`). If no spec defines the expected behavior and you chose it from a project convention, put that choice in the name so a reviewer sees the assumption (e.g., `falls back to UTC when no timezone is set`).
- Run the new test against the **unfixed** code and confirm it fails **for the exact intended bug** (not a compile error, missing mock, or typo). A test that fails for another reason proves nothing about the fix.
- If an existing test was asserting the buggy behavior, note that explicitly before updating it.
- If a clean automated test seam does not exist (e.g., native OS gesture or hardware audio), keep a deterministic executable repro command/script as the verifier and state why.

### 4. Apply the smallest proven fix (Green)
- Change only what the proven root cause requires.
- Do **not** bundle unrelated refactors or unverified secondary bugs into the same fix; record secondary issues separately as follow-ups. A mixed change hides which edit fixed the bug and is harder to review or revert.
- Never weaken assertions or reshape a test to match a broken implementation; that hides the bug instead of fixing it.
- Re-run the regression test and confirm it transitions **Red -> Green**.

### 5. Re-verify on the real surface
- Re-compile and re-run the exact Step 1 reproduction on the real surface; confirm the symptom is gone. A green test alone does not prove that the compiled app works.
- **Verify the trade-off on the real surface:** If your fix weakens or removes a watchdog, retry, timeout, cache, or guard, actively trigger the original failure condition on the real surface (e.g., stall/stop the dependency, drop network, feed bad input) to prove safety/recovery still works—not just in a unit test.
- Run the repository's full verification command (e.g., `verify`, `check`, `test`, `typecheck`, `lint`).

### 6. Clean up & report evidence
- Remove every temporary `[REPRO-DEBUG]` log, scratch harness, and leftover file (`git diff` check).
- Stop background servers, watchers, or emulators/simulators that you started.
- Report concisely:
  1. **Repro (before):** Exact command/surface and observed failure (with the failure rate for a flaky bug).
  2. **Root cause:** File/symbol and proven mechanism (plus any hypotheses ruled out).
  3. **Test (Red -> Green):** Test name/path, pre-fix failure reason, post-fix pass.
  4. **Real-surface verification (after):** Re-compiled check on the real surface + trade-off check + full repo verify result.
  5. **Limits / follow-ups:** Anything untestable locally (e.g., real trackpad/mic/hardware) or separate bugs noticed along the way.

---

## Escalating Human-Only Steps

Ask the user **only** for steps an agent cannot perform safely or technically:
- Interactive login, SSO, 2FA/OTP, CAPTCHA
- Missing secrets or `.env` credentials
- Physical-only hardware checks (real microphone wakeword, physical trackpad pinch, real-device sensors)
- Irreversible external actions (billing, deploys, deleting accounts/data)

Before asking:
1. Check what the repo already provides (seed accounts, saved browser sessions, mock servers, `.env.example`).
2. Never add auth-bypass hacks or extract credentials from keychains/browsers without permission.
3. Continue any unblocked code reading or lower-layer diagnosis first, then ask for the single smallest action using this format:

```text
Blocked at: <exact step>
Done so far: <what you ran and observed, 1-2 lines>
Need from you: <one concrete action, ideally reusable like saving a session>
Next step: <what this unlocks immediately>
```
