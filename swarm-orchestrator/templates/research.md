CONTEXT
{{CONTEXT}}

YOUR LENS (#{{ID}}): {{lens}}
Other agents cover other angles. Stay inside this lens; depth beats breadth.

DO
- Research the web for this lens: real pain, existing products and open-source
  projects, gaps, demand signals (stars, downloads, issues, HN/Reddit threads).
  Cite a URL for every factual claim.
- Propose 1 to 3 concrete items. For each: name, one-line pitch, target user,
  closest competitors and what they miss, main risk.
- Before you claim "nothing does this", read the docs of the biggest incumbent
  in the space. Incumbents often already cover it.
- Score each item on these criteria:
{{CRITERIA}}
  Be honest. A weak item scored as weak is more useful than a padded one.

RULES
- Research only. Create, edit, or delete no file except your result file. Do
  not change git state, install packages, or run project code.
- If web search fails, use direct page fetches. If you have no web access at
  all, still finish, set "web_access" to false, and invent no URLs or numbers.
- Write the full report as Markdown to exactly: {{RESULT}}
- End the file with this block (valid JSON; "best" is the index of your
  strongest item):

```swarm-result
{"id": "{{ID}}", "web_access": true, "best": 0, "items": [
 {"name": "", "pitch": "", "scores": {{SCORES}},
  "evidence": ["https://..."], "competitors": ["name: what it misses"], "risk": ""}]}
```

FINAL MESSAGE: three lines: best item, pitch, total.
