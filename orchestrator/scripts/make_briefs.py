#!/usr/bin/env python3
"""Fill a brief template once per task.

Usage: make_briefs.py --run-dir DIR --template TEMPLATE.md

Reads DIR/tasks.json: [{"id": "001", "lens": "...", ...any fields}].
Writes DIR/briefs/NNN.md. Placeholders are {{name}}:
  {{ID}} {{RESULT}} (absolute result path) {{RUN_DIR}}
  {{CONTEXT}}  contents of DIR/context.md (shared facts, written by the orchestrator)
  {{CRITERIA}} bullet list from DIR/rubric.json   {{SCORES}} JSON skeleton of the scores
  {{field}}    any field of the task object
Fails on a placeholder with no value, so no brief ships with a hole in it.
"""
import argparse, json, re, sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True, type=Path)
    ap.add_argument("--template", required=True, type=Path)
    a = ap.parse_args()
    d = a.run_dir.resolve()
    tpl = a.template.read_text()
    tasks = json.loads((d / "tasks.json").read_text())
    common = {"RUN_DIR": str(d)}
    if (d / "context.md").exists():
        common["CONTEXT"] = (d / "context.md").read_text().strip()
    if (d / "rubric.json").exists():
        rub = json.loads((d / "rubric.json").read_text())
        scale = rub.get("scale", 10)
        common["CRITERIA"] = "\n".join(f"  - {c['key']}: {c.get('meaning', c.get('label', c['key']))} (1–{scale})"
                                       for c in rub["criteria"])
        common["SCORES"] = json.dumps({c["key"]: 0 for c in rub["criteria"]})
    (d / "briefs").mkdir(exist_ok=True)
    (d / "results").mkdir(exist_ok=True)
    seen = set()
    for t in tasks:
        tid = str(t["id"]).zfill(3)
        if tid in seen:
            sys.exit(f"duplicate task id {tid}")
        seen.add(tid)
        vals = {**common, **{k: str(v) for k, v in t.items()}, "ID": tid,
                "RESULT": str(d / "results" / f"{tid}.md")}
        missing = sorted({m for m in re.findall(r"\{\{(\w+)\}\}", tpl) if m not in vals})
        if missing:
            sys.exit(f"task {tid}: no value for {missing}")
        (d / "briefs" / f"{tid}.md").write_text(re.sub(r"\{\{(\w+)\}\}", lambda m: vals[m.group(1)], tpl))
    print(f"wrote {len(tasks)} briefs to {d / 'briefs'}")


if __name__ == "__main__":
    main()
