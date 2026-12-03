---
name: repro-fix
description: >-
  Reproduce bugs on the real compiled and running application before fixing them,
  isolate the proven root cause, lock it down with a failing behavior test first
  (red to green), apply the smallest justified fix, and re-verify both the fix
  and its trade-offs on the live surface. Use whenever investigating or fixing a
  bug, regression, crash, UI glitch, flaky test, or runtime error ("reproduce and
  fix", "find the root cause", "debug this", "재현해서 고쳐줘", "원인 찾아줘",
  "버그 수정해줘") across web, mobile (iOS/Android), desktop, CLI, or backend
  projects.
---

# repro-fix — reproduce on the real app, test first, then fix

Fix bugs with proof from the real compiled and running system—never from static reading or mocks alone when the runtime is reachable.

Obey the repository's own agent rules (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and similar) first; they win over this skill.

## Tool names

This skill works in any agent that supports Agent Skills (Codex, Claude Code, Antigravity, OpenCode, Devin and others). It names actions, not tools:

- **Ask the user**: use your agent's question tool if it has one; otherwise ask in a message and wait.
- **Run a command**: use your shell tool.
- **Inspect a screenshot or recording**: use your agent's image viewer when verifying UI bugs.

## Flow

1. Reproduce live -> 2. Enforce safety -> 3. Prove root cause -> 4. Write failing test (Red) -> 5. Minimal fix (Green) -> 6. Re-verify live + trade-off -> 7. Clean up & report

### 1. Reproduce on the real surface first
- Build/compile the real target and run it on the surface where the symptom happens (real browser, iOS Simulator, Android Emulator, desktop app, CLI, or local server).
- Capture concrete failing evidence (exact command, log line, exit code, HTTP response, or screenshot/DOM state) **before** editing production code.
- If the repo already has a launch/verify script or test suite, use it instead of inventing a new harness.
- Once confirmed on the real UI/device surface, you may tighten the inner loop to a lower layer (CLI, API, or test runner) for fast iteration, then return to the real surface at Step 6.

### 2. Enforce runtime & environment safety
- **Pin device targets explicitly:** Always pass `adb -s <emulator-serial>` or a specific iOS Simulator UDID. Never target an unpinned default device when a physical phone/tablet may be connected, unless the user explicitly asks to test on real hardware.
- **Never hang on stdin:** Pass non-interactive flags, `< /dev/null`, or explicit timeouts. Never run bare `cat`, interactive `sudo`, or blocking prompts.
- **Avoid machine overload & noise:** Do not stack concurrent heavy builds (`xcodebuild`, `gradle`, `swift test`, full bundler builds). Use headless/muted modes (e.g., dummy audio driver for games/media). Clean build caches with the build tool (`./gradlew clean`, `xcodebuild clean`, `swift package clean`), not blind `rm`.
- **Keep secrets out of logs:** Redact tokens, keys, and credentials as `<REDACTED>`.

### 3. Prove the root cause
- Inspect the code path and runtime output until you can state the exact mechanism causing the symptom.
- For subtle, timing, or multi-factor bugs:
  - Add temporary logs tagged `[REPRO-DEBUG]` to observe real state/timing at runtime.
  - Perform a single-variable check (toggle or isolate the suspected cause) so you confirm it drives the symptom instead of guessing.
- **Diagnosis-only exit:** If the user asked only to investigate or explain the bug ("don't edit code", "find the cause first", "코드는 수정하지 마"), stop here and report the proven cause + evidence without editing files.

### 4. Write a failing behavior test first (Red)
- Add a regression test at the **public seam** (API, CLI, component/screen behavior, or service boundary) asserting observable behavior—never private internals.
- Name the test like a specification (including any convention-based default you relied on).
- Run the new test against the **unfixed** code and confirm it fails **for the exact intended bug** (not a compile error, missing mock, or typo).
- If an existing test was asserting the buggy behavior, note that explicitly before updating it.
- If a clean automated test seam does not exist (e.g., native OS gesture or hardware audio), keep a deterministic executable repro command/script as the verifier and state why.

### 5. Apply the smallest proven fix (Green)
- Change only what the proven root cause requires.
- Do **not** bundle unrelated refactors or unverified secondary bugs into the same fix; record secondary issues separately as follow-ups.
- Never weaken assertions or reshape a test to match a broken implementation.
- Re-run the regression test and confirm it transitions **Red -> Green**.

### 6. Re-verify on the real compiled & running surface
- Re-compile and re-run the exact Step 1 reproduction on the real app/browser/device/CLI; confirm the symptom is gone.
- **Verify the trade-off on the real surface:** If your fix weakens or removes a watchdog, retry, timeout, cache, or guard, actively trigger the original failure condition on the real running app (e.g., stall/stop the dependency, drop network, feed bad input) to prove safety/recovery still works—not just in a unit test.
- Run the repository's full verification command (e.g., `verify`, `check`, `test`, `typecheck`, `lint`).

### 7. Clean up & report evidence
- Remove every temporary `[REPRO-DEBUG]` log, scratch harness, and leftover file (`git diff` check).
- Stop background servers, watchers, or emulators/simulators that you started.
- Report concisely:
  1. **Repro (before):** Exact command/surface and observed failure.
  2. **Root cause:** File/symbol and proven mechanism (plus any hypotheses ruled out).
  3. **Test (Red -> Green):** Test name/path, pre-fix failure reason, post-fix pass.
  4. **Real-run verification (after):** Re-compiled live check + trade-off check + full repo verify result.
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
