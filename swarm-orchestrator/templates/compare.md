CONTEXT
{{CONTEXT}}

YOUR OPTION (#{{ID}}): {{option}}
Other agents research the other options with the same criteria. Go deep on
this one; compare to others only where it matters.

DO
- Find the facts that decide the choice: license, pricing, resource needs,
  maintenance (last release, open issue trend), hard limits, migration cost.
  Prefer official docs, changelogs, and the repository over blog posts. Cite a
  URL for each fact.
- Score the option on:
{{CRITERIA}}
- State the conditions under which this option is the right pick, and when it
  is the wrong one.

RULES
- Research only. Write no file except your result file. Invent no numbers; if
  you cannot find a fact, say "unknown".
- Write the report as Markdown to exactly: {{RESULT}}
- End the file with:

```swarm-result
{"id": "{{ID}}", "web_access": true, "best": 0, "items": [
 {"name": "{{option}}", "pitch": "one line: who should pick it", "scores": {{SCORES}},
  "facts": {"license": "", "price": "", "resources": "", "last_release": ""},
  "evidence": ["https://..."], "risk": ""}]}
```
