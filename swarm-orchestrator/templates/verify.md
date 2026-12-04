You are checking one claim that another agent made. Assume it may be wrong.

CLAIM (#{{ID}}): {{claim}}
WHERE IT CAME FROM: {{source}}

DO
- Find primary evidence: official docs, changelog, repository, registry, or
  the product page. Secondary posts do not settle it.
- Decide: "true", "false", or "unclear". "Partly true" is "false" with a note.

RULES
- Research only. Write no file except your result file.
- Write a short note to exactly: {{RESULT}}
- End the file with:

```swarm-result
{"id": "{{ID}}", "verdict": "true|false|unclear", "correction": "", "evidence": ["https://..."]}
```
