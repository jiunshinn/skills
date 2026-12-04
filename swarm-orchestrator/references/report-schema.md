# synthesis.json

You write this file after you read `digest.md`, read the strongest reports,
and verify the key claims. `build_report.py` merges it with `data.json`.
All fields are optional; a missing field hides its section. Text is plain;
`**bold**` is the only markup. Write it in the language the user uses.

```json
{
  "title": "What to build on serve-sim + serve-emu",
  "question": "The user's question, one sentence",
  "recommendation": {
    "headline": "One sentence: the pick",
    "summary": "2–3 sentences: what it is and why",
    "points": ["**Reason** with the evidence behind it", "…"],
    "check_first": ["A cheap test that could kill the idea before real work", "…"]
  },
  "themes": {"parity": "iOS vs Android parity", "timeline": "Debug timeline"},
  "item_themes": {"001": "parity", "002": "timeline"},
  "shortlist": [
    {"name": "Parity tool", "lenses": ["003", "026"], "why": "…", "risk": "…"}
  ],
  "claims": [
    {"ok": true, "text": "serve-sim: 2,967 stars", "source": "https://github.com/…"},
    {"ok": false, "text": "\"AndroidWorld is archived\" (#032) is false: it is active"},
    {"ok": null, "text": "Could not verify: …"}
  ],
  "avoid": ["**Device farms**: crowded (…), unclear licensing"],
  "run_notes": [
    "Reports came from DeepSeek (32), Kiro (42), …",
    "First attempt: all agents failed on a missing API key; fixed and reran"
  ]
}
```

- `item_themes` maps a lens id to a theme key, for each lens's **best** item.
  Every value must be a key in `themes` (the build fails otherwise). Use 8–18
  themes; put one-off items in a catch-all theme such as `"other"`.
- `claims`: `ok: true` verified, `false` refuted, `null` could not check.
  Give a source URL for each one you checked.
- `run_notes`: what a reader needs to trust the numbers: which models wrote
  how many reports, what failed and why, what you fixed by hand.
