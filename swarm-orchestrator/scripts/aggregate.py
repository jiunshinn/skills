#!/usr/bin/env python3
"""Collect swarm reports into data.json and a compact digest.md.

Usage: aggregate.py --run-dir DIR

For scored research (recipes/research.md). Reads DIR/rubric.json,
DIR/tasks.json (each task has "id" and "lens"), DIR/results/*.md, DIR/status.json.
Writes DIR/data.json (input to build_report.py) and DIR/digest.md (read this
instead of every report when you cluster themes). Prints problems to fix:
missing reports, bad JSON, totals that do not match their scores.

Totals are recomputed from the per-criterion scores, because agents often add
wrong. Scores are converted to percent of the rubric maximum. When reports come
from more than one model, an adjusted score removes each model's average bias:
  adjusted = pct - mean(pct of that model's best items) + mean(pct of all best items)
The adjustment runs only when at least two models have 3+ reports each; with
fewer it mostly moves noise. It also assumes lenses were spread across models
at random: a model that got the hard lenses looks biased low.
"""
import argparse, json, re, statistics
from pathlib import Path

RESULT_RE = re.compile(r"```swarm-result\s*\n(.*?)\n```", re.S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True, type=Path)
    d = ap.parse_args().run_dir
    rubric = json.loads((d / "rubric.json").read_text())
    crit = [c["key"] for c in rubric["criteria"]]
    scale = rubric.get("scale", 10)
    max_total = scale * len(crit)
    lenses = {str(l["id"]).zfill(3): l.get("lens", l.get("title", "")) for l in json.loads((d / "tasks.json").read_text())}
    status = {}
    if (d / "status.json").exists():
        status = json.loads((d / "status.json").read_text()).get("tasks", {})

    problems, rows = [], []
    for lid, lens in sorted(lenses.items()):
        p = d / "results" / f"{lid}.md"
        if not p.exists():
            problems.append(f"{lid}: no report (look for a stray file: find {d} -name '*{lid}*')")
            continue
        m = RESULT_RE.search(p.read_text(errors="replace"))
        if not m:
            problems.append(f"{lid}: no swarm-result block")
            continue
        try:
            res = json.loads(m.group(1))
        except json.JSONDecodeError as e:
            problems.append(f"{lid}: bad JSON ({e})")
            continue
        st = status.get(lid, {})
        model = st.get("label") or res.get("model") or "unknown"
        items = res.get("items") or []
        best_i = res.get("best", 0) if isinstance(res.get("best"), int) else 0
        for i, it in enumerate(items):
            sc = it.get("scores") or {}
            missing = [k for k in crit if not isinstance(sc.get(k), (int, float))]
            if missing:
                problems.append(f"{lid} item {i}: missing scores {missing}")
            total = sum(float(sc.get(k, 0) or 0) for k in crit)
            claimed = it.get("total")
            if isinstance(claimed, (int, float)) and abs(claimed - total) > 0.01:
                problems.append(f"{lid} item {i}: total {claimed} != sum {total:g} (using the sum)")
            rows.append({
                "lens_id": lid, "lens": lens, "model": model, "best": i == best_i,
                "web": res.get("web_access", None),
                "name": str(it.get("name", "?"))[:80], "pitch": str(it.get("pitch", ""))[:300],
                "scores": {k: sc.get(k) for k in crit}, "total": total,
                "pct": round(total / max_total * 100, 1) if max_total else 0,
                "evidence": [str(u) for u in (it.get("evidence") or [])][:8],
                "competitors": [str(c) for c in (it.get("competitors") or [])][:8],
                "risk": str(it.get("risk", ""))[:300],
            })

    best = [r for r in rows if r["best"]]
    gm = statistics.mean(r["pct"] for r in best) if best else 0
    models = {}
    for r in best:
        models.setdefault(r["model"], []).append(r["pct"])
    mstats = {m: {"n": len(v), "mean": round(statistics.mean(v), 1)} for m, v in models.items()}
    adjust = sum(1 for s in mstats.values() if s["n"] >= 3) >= 2
    for r in rows:
        ms = mstats.get(r["model"])
        r["adj"] = round(r["pct"] - ms["mean"] + gm, 1) if adjust and ms and ms["n"] >= 3 else r["pct"]

    no_web = sorted({r["lens_id"] for r in rows if r["web"] is False})
    data = {"rubric": rubric, "max_total": max_total, "lens_count": len(lenses),
            "report_count": len({r["lens_id"] for r in rows}), "global_mean": round(gm, 1),
            "models": mstats, "bias_adjusted": adjust, "no_web": no_web, "problems": problems, "rows": rows}
    (d / "data.json").write_text(json.dumps(data, indent=1))

    lines = ["| lens | best item | model | pct | adj | pitch |", "|---|---|---|---|---|---|"]
    for r in sorted(best, key=lambda r: -r["adj"]):
        pitch = r["pitch"].replace("|", "/")
        lines.append(f"| {r['lens_id']} | {r['name']} | {r['model']} | {r['pct']} | {r['adj']} | {pitch} |")
    (d / "digest.md").write_text("\n".join(lines) + "\n")

    print(f"reports {data['report_count']}/{len(lenses)}, items {len(rows)}, mean best {gm:.1f}%")
    print("models:", json.dumps(mstats), "| bias adjustment", "ON" if adjust else "OFF (needs 2+ models with 3+ reports)")
    if no_web:
        print("no web access:", ",".join(no_web))
    for p in problems:
        print("PROBLEM", p)


if __name__ == "__main__":
    main()
