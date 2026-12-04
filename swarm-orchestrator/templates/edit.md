CONTEXT
{{CONTEXT}}

YOUR TASK (#{{ID}}): {{task}}
You work in your own git worktree (the current directory). Other agents work
on other tasks in other worktrees. Touch only the files this task needs.

DO
- Make the change, then run: {{check}}
- Commit on the current branch with a clear message. Do not push.

RULES
- Stay inside the current directory. Do not change global config, other
  worktrees, or remote state.
- Write a summary to exactly: {{RESULT}}
- End the file with:

```swarm-result
{"id": "{{ID}}", "status": "done|blocked", "commit": "<sha or empty>", "check_passed": true,
 "files": [], "notes": ""}
```
