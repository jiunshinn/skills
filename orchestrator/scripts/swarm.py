#!/usr/bin/env python3
"""Run a swarm of headless agent CLIs over a set of briefs.

  swarm.py run    --run-dir DIR [--config DIR/runners.json] [--only 001,002] [--skip-runner a,b] [--dry-run]
  swarm.py canary --run-dir DIR [--config ...] [--per-runner 1]
  swarm.py status --run-dir DIR
  swarm.py wait   --run-dir DIR [--timeout 3600]

DIR layout: briefs/NNN.md (one per task), results/NNN.md (written by workers),
logs/, status.json, events.log. Optional tasks.json ([{"id": "001", "cwd": "..."}])
gives a task its own working directory (e.g. a git worktree for edit tasks).

A task is done only when its result file passes validation. Exit codes are not
trusted: agent CLIs often exit 0 after an auth error, a rate limit, or a refusal.

runners.json:
{
  "timeout_s": 1200,
  "validate": "block",          # "file" | "block" (```swarm-result JSON) | "items" (block with non-empty items)
  "breaker": 3,                 # disable a runner after N failures with no success (0 = off)
  "runners": [
    {"name": "ds", "label": "DeepSeek V4.1 Flash",
     "cmd": ["opencode", "run", "--archived", "-m", "ollama/deepseek-v4.1-flash:cloud", "--auto", "{prompt}"],
     "concurrency": 2},
    {"name": "glm", "label": "GLM 5.3 Flash", "cmd": [...], "concurrency": 4,
     "overflow": true, "max_tasks": 50}
  ]
}
Placeholders in cmd: {prompt} (brief text), {result} (result path), {id}.
"stdin": true pipes the brief instead. Optional per runner: cwd, env, max_tasks.

Scheduling: runners are a fallback chain in list order. A task first goes to the
earliest runner it has not tried. A runner with "overflow": true also takes
fresh tasks whenever it has a free slot, so its slots add to the pool instead of
waiting for failures. Failed tasks move down the chain; disabled runners
(breaker or --skip-runner) are skipped.
"""
import argparse, json, os, re, signal, subprocess, sys, threading, time
from pathlib import Path

RESULT_RE = re.compile(r"```swarm-result\s*\n(.*?)\n```", re.S)
DEFAULT_CONFIG = "runners.json"


def validate(path: Path, mode: str):
    if not path.exists() or path.stat().st_size == 0:
        return False, "no result file"
    if mode == "file":
        return True, "ok"
    m = RESULT_RE.search(path.read_text(errors="replace"))
    if not m:
        return False, "result has no swarm-result block"
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        return False, f"swarm-result JSON invalid: {e}"
    if not isinstance(data, dict):
        return False, "swarm-result is not a JSON object"
    if mode == "items" and not (isinstance(data.get("items"), list) and data["items"]):
        return False, "swarm-result has no items"
    return True, "ok"


def log_tail(path: Path, n=300):
    try:
        return path.read_text(errors="replace")[-n:].strip().replace("\n", " | ")
    except OSError:
        return ""


def load_status(d: Path):
    p = d / "status.json"
    if p.exists():
        try:
            return json.loads(p.read_text())
        except json.JSONDecodeError:
            pass
    return {"tasks": {}, "runners": {}}


class Swarm:
    def __init__(self, d: Path, cfg: dict, ids, skip=(), dry=False, quiet_state=False):
        self.d, self.cfg, self.dry = d, cfg, dry
        self.write_state = not (dry or quiet_state)
        self.timeout = cfg.get("timeout_s", 1200)
        self.mode = cfg.get("validate", "block")
        self.breaker = cfg.get("breaker", 3)
        self.runners = [r for r in cfg["runners"] if r["name"] not in skip]
        self.rn = {r["name"]: r for r in self.runners}
        self.busy = {n: 0 for n in self.rn}
        self.started = {n: 0 for n in self.rn}
        self.wins = {n: 0 for n in self.rn}
        self.fails = {n: 0 for n in self.rn}
        self.cv = threading.Condition()
        task_meta = {}
        if (d / "tasks.json").exists():
            task_meta = {str(t["id"]).zfill(3): t for t in json.loads((d / "tasks.json").read_text())}
        self.meta = task_meta
        for sub in ("logs", "results"):
            (d / sub).mkdir(exist_ok=True)
        st = load_status(d)
        self.all = st.get("tasks", {})
        self.labels = st.get("runners", {})
        self.labels.update({r["name"]: r.get("label", r["name"]) for r in self.runners})
        self.tasks = {}
        for t in ids:
            task = dict(self.all.get(t, {}))
            ok, _ = validate(self.result(t), self.mode)
            if ok:
                task.setdefault("runner", "pre-existing")
                task["state"] = "done"
            else:
                # A new invocation retries every runner (auth or quota may be fixed now).
                task["history"] = task.get("history", []) + task.get("attempts", [])
                task.update(state="pending", attempts=[])
                task.pop("runner", None)
            self.tasks[t] = task

    def result(self, t):
        return self.d / "results" / f"{t}.md"

    def event(self, msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        if self.write_state:
            with open(self.d / "events.log", "a") as f:
                f.write(line + "\n")

    def save(self):
        if not self.write_state:
            return
        merged = dict(sorted({**self.all, **self.tasks}.items()))
        counts = {}
        for t in merged.values():
            counts[t["state"].split(":")[0]] = counts.get(t["state"].split(":")[0], 0) + 1
        out = {"updated": time.strftime("%Y-%m-%dT%H:%M:%S"), "pid": os.getpid(), "counts": counts,
               "runners": self.labels,
               "runner_stats": {n: {"ok": self.wins[n], "fail": self.fails[n], "busy": self.busy[n],
                                    "disabled": self.disabled(n)} for n in self.rn},
               "tasks": merged}
        tmp = self.d / "status.tmp"
        tmp.write_text(json.dumps(out, indent=1))
        tmp.replace(self.d / "status.json")

    def disabled(self, n):
        return bool(self.breaker) and self.wins[n] == 0 and self.fails[n] >= self.breaker

    def available(self, r):
        n = r["name"]
        cap = r.get("max_tasks")
        return (not self.disabled(n) and self.busy[n] < r.get("concurrency", 2)
                and (cap is None or self.started[n] < cap))

    def tried(self, t):
        return {a["runner"] for a in self.tasks[t]["attempts"]}

    def next_runner_for(self, t):
        """Earliest untried runner that is still usable (may be busy)."""
        for r in self.runners:
            n = r["name"]
            cap = r.get("max_tasks")
            if n in self.tried(t) or self.disabled(n) or (cap is not None and self.started[n] >= cap):
                continue
            return r
        return None

    def pick(self):
        """Return (task, runner) to start now, or None. Called under self.cv."""
        pending = [t for t, v in self.tasks.items() if v["state"] == "pending"]
        for t in pending:
            r = self.next_runner_for(t)
            if r is None:
                self.tasks[t]["state"] = "failed"
                self.event(f"[{t}] FAILED on every runner")
                continue
            if self.available(r):
                return t, r
        for t in pending:  # overflow: spare slots take fresh tasks
            if self.tasks[t]["state"] != "pending":
                continue
            for r in self.runners:
                if r.get("overflow") and r["name"] not in self.tried(t) and self.available(r):
                    return t, r
        return None

    def launch(self, t, r):
        brief = (self.d / "briefs" / f"{t}.md").read_text()
        res = self.result(t)
        log = self.d / "logs" / f"{t}.{r['name']}.log"
        cmd = [c.replace("{result}", str(res)).replace("{id}", t) for c in r["cmd"]]
        cmd = [brief if c == "{prompt}" else c for c in cmd]
        cwd = self.meta.get(t, {}).get("cwd") or r.get("cwd")
        if self.dry:
            return False, "dry-run: " + " ".join("<brief>" if c == brief else c for c in cmd) + (f"  (cwd {cwd})" if cwd else "")
        t0 = time.time()
        with open(log, "w") as lf:
            try:
                p = subprocess.Popen(cmd, stdin=subprocess.PIPE if r.get("stdin") else subprocess.DEVNULL,
                                     stdout=lf, stderr=subprocess.STDOUT, cwd=cwd,
                                     env={**os.environ, **r.get("env", {})}, start_new_session=True, text=True)
            except OSError as e:
                return False, f"cannot start: {e}"
            try:
                p.communicate(brief if r.get("stdin") else None, timeout=self.timeout)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
                return False, f"timeout after {self.timeout}s; log tail: {log_tail(log)}"
        ok, why = validate(res, self.mode)
        return (True, f"ok in {round(time.time() - t0)}s") if ok else (False, f"exit {p.returncode}, {why}; log tail: {log_tail(log)}")

    def worker(self, t, r):
        n = r["name"]
        ok, msg = self.launch(t, r)
        with self.cv:
            self.busy[n] -= 1
            task = self.tasks[t]
            task["attempts"].append({"runner": n, "ok": ok, "msg": msg[:800]})
            if ok:
                self.wins[n] += 1
                task.update(state="done", runner=n, label=self.labels.get(n, n))
            else:
                self.fails[n] += 1
                task["state"] = "pending"
                if self.breaker and self.wins[n] == 0 and self.fails[n] == self.breaker:
                    self.event(f"BREAKER {n}: {self.fails[n]} failures, no success; runner disabled")
            self.event(f"[{t}] {n}: {'OK' if ok else 'FAIL'} {msg[:200]}")
            self.save()
            self.cv.notify_all()

    def run(self):
        if self.dry:
            for t in self.tasks:
                r = self.next_runner_for(t)
                print(f"[{t}] -> {r['name'] if r else 'NO RUNNER'}: {self.launch(t, r)[1] if r else ''}")
            return True
        with self.cv:
            self.save()
            while True:
                nxt = self.pick()
                if nxt:
                    t, r = nxt
                    self.tasks[t]["state"] = f"running:{r['name']}"
                    self.busy[r["name"]] += 1
                    self.started[r["name"]] += 1
                    threading.Thread(target=self.worker, args=(t, r), daemon=True).start()
                    self.save()
                    continue
                if not any(v["state"].startswith(("pending", "running")) for v in self.tasks.values()):
                    break
                self.cv.wait(timeout=5)
            self.save()
        c = {}
        for v in self.tasks.values():
            c[v["state"]] = c.get(v["state"], 0) + 1
        self.event("SUMMARY " + json.dumps(c))
        return c.get("failed", 0) == 0


def cmd_status(d: Path, final=False):
    st = load_status(d)
    tasks = st.get("tasks", {})
    print(f"updated {st.get('updated')}  counts {json.dumps(st.get('counts', {}))}")
    for n, s in st.get("runner_stats", {}).items():
        print(f"  runner {n:<16} ok {s['ok']:<4} fail {s['fail']:<4} busy {s['busy']:<3}{'  DISABLED' if s['disabled'] else ''}")
    running = [t for t, v in tasks.items() if v["state"].startswith("running")]
    failed = [t for t, v in tasks.items() if v["state"] == "failed"]
    if running:
        print("  running:", ", ".join(f"{t}({tasks[t]['state'].split(':', 1)[1]})" for t in running))
    if failed:
        print("  failed:", ",".join(failed))
        for t in failed[:5]:
            last = (tasks[t].get("attempts") or [{}])[-1]
            print(f"    {t}: {last.get('runner')}: {last.get('msg', '')[:160]}")


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except (OSError, TypeError):
        return False


def cmd_wait(d: Path, timeout: int):
    """Block until the run finishes (no pending/running tasks, or its process is gone)."""
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        st = load_status(d)
        c = st.get("counts", {})
        if c != last:
            print(time.strftime("%H:%M:%S"), json.dumps(c), flush=True)
            last = c
        active = c.get("pending", 0) + c.get("running", 0)
        if st.get("tasks") and (active == 0 or not alive(st.get("pid"))):
            cmd_status(d)
            return 0 if c.get("failed", 0) == 0 and active == 0 else 1
        time.sleep(10)
    print("wait: timeout")
    return 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["run", "canary", "status", "wait"])
    ap.add_argument("--run-dir", required=True, type=Path)
    ap.add_argument("--config", type=Path)
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-runner", default="")
    ap.add_argument("--per-runner", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    d = a.run_dir
    if a.action == "status":
        return cmd_status(d)
    if a.action == "wait":
        sys.exit(cmd_wait(d, a.timeout))
    cfg = json.loads((a.config or d / DEFAULT_CONFIG).read_text())
    ids = sorted(p.stem for p in (d / "briefs").glob("*.md"))
    if not ids:
        sys.exit(f"no briefs in {d / 'briefs'}")
    skip = {s.strip() for s in a.skip_runner.split(",") if s.strip()}
    if a.only:
        want = {x.strip().zfill(3) for x in a.only.split(",")}
        ids = [i for i in ids if i in want]

    if a.action == "canary":
        # Every runner gets its own task(s), all in parallel, no fallback.
        runners = [r for r in cfg["runners"] if r["name"] not in skip]
        k = a.per_runner
        jobs, out = [], {}
        for i, r in enumerate(runners):
            picks = ids[i * k:(i + 1) * k] or ids[:k]
            sub = dict(cfg, runners=[r], breaker=0)
            jobs.append((r, Swarm(d, sub, picks, dry=a.dry_run, quiet_state=True)))
        def go(r, s):
            out[r["name"]] = s.run()
        th = [threading.Thread(target=go, args=j) for j in jobs]
        [x.start() for x in th]
        [x.join() for x in th]
        passed = [r for r in runners if out.get(r["name"])]
        if not a.dry_run:  # record canary tasks (with their model) in status.json
            st = load_status(d)
            for r, s in jobs:
                st.setdefault("tasks", {}).update(s.tasks)
                st.setdefault("runners", {})[r["name"]] = r.get("label", r["name"])
            st["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            st["counts"] = {}
            for v in st["tasks"].values():
                st["counts"][v["state"]] = st["counts"].get(v["state"], 0) + 1
            (d / "status.json").write_text(json.dumps(st, indent=1))
        print("CANARY", json.dumps({n: ("dry-run" if a.dry_run else "pass" if ok else "FAIL") for n, ok in out.items()}))
        if not a.dry_run:
            # The canary's results count: the main run skips tasks that already have a valid result.
            (d / "runners.passed.json").write_text(json.dumps(dict(cfg, runners=passed), indent=1))
            print(f"wrote {d / 'runners.passed.json'} ({len(passed)}/{len(runners)} runners). "
                  "Use it with: swarm.py run --config", d / "runners.passed.json")
        sys.exit(0 if len(passed) == len(runners) else 1)

    sys.exit(0 if Swarm(d, cfg, ids, skip=skip, dry=a.dry_run).run() else 1)


if __name__ == "__main__":
    main()
