#!/usr/bin/env python3
"""Build a self-contained HTML report from data.json + synthesis.json.

Usage: build_report.py --run-dir DIR [--out DIR/report.html]

synthesis.json is written by the orchestrator after it reads the digest,
verifies claims, and clusters themes. See references/report-schema.md.
All text is inserted as escaped plain text; **bold** is the only markup.
"""
import argparse, json
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "report-template.html"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    d = a.run_dir
    data = json.loads((d / "data.json").read_text())
    syn_path = d / "synthesis.json"
    syn = json.loads(syn_path.read_text()) if syn_path.exists() else {}
    unknown = set(syn.get("item_themes", {}).values()) - set(syn.get("themes", {}))
    if unknown:
        raise SystemExit(f"item_themes uses theme keys not in themes: {sorted(unknown)}")
    payload = json.dumps({"data": data, "syn": syn}).replace("</", "<\\/")
    html = TEMPLATE.read_text()
    title = syn.get("title", "Swarm research report")
    html = html.replace("__TITLE__", title.replace("&", "&amp;").replace("<", "&lt;"))
    html = html.replace("/*__DATA__*/", "const DATA=" + payload + ";")
    out = a.out or d / "report.html"
    out.write_text(html)
    print(out)


if __name__ == "__main__":
    main()
