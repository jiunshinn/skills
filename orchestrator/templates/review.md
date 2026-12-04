CONTEXT
{{CONTEXT}}

YOUR AREA (#{{ID}}): {{area}}
Other agents review other areas. Read outside your area only to understand
callers and contracts.

DO
- Look for: {{focus}}
- For each finding, give file, line, what goes wrong, a concrete input or
  sequence that triggers it, and how sure you are. Read the code path end to
  end before you report; a guess with no trigger is not a finding.
- Report nothing rather than padding. Zero findings is a valid result.

RULES
- Read only. Do not edit, format, or create files except your result file. Do
  not run builds, tests, or git commands that change state.
- Write the report to exactly: {{RESULT}}
- End the file with:

```swarm-result
{"id": "{{ID}}", "findings": [
 {"file": "", "line": 0, "severity": "high|medium|low", "summary": "",
  "trigger": "", "confidence": "high|medium|low"}]}
```
