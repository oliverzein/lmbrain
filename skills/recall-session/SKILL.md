---
name: recall-session
description: Query LMBrain (NotebookLM) for current project context — architecture, status, next steps, and open problems. Run at the start of a session to restore project memory.
---

# /recall-session — Retrieve Project Context from LMBrain

Queries LMBrain for stored knowledge about the current project. Run this at the start of a session to pick up where you left off.

## Prerequisites

Check `lmbrain` notebook is registered:
```bash
python ~/.claude/skills/notebooklm/scripts/run.py notebook_manager.py list
```
If `lmbrain` is absent, tell the user: "Run `/notebooklm` to register your LMBrain notebook first."

## Workflow

**Step 1: Read project name**

Use the CWD basename as the project name.

**Step 2: Query LMBrain**

```bash
# Replace {project} with CWD basename before running
python ~/.claude/skills/notebooklm/scripts/run.py ask_question.py \
  --question "What is the current architecture, status, next steps, and any open problems for the {project} project? Please be specific and cite the most recent session entries." \
  --notebook-id lmbrain
```

**Step 3: Present context**

Display the answer as structured project context.

If `ask_question.py` exits with a non-zero code, prints "Failed to get answer", or returns fewer than 20 words of actual content, tell the user:
> "LMBrain has no sessions stored for this project yet. Run `/wrap-session` at the end of a session to start building your project memory."

## Error Handling

| Scenario | Response |
|---|---|
| `lmbrain` notebook not in library | Tell user to run `/notebooklm` to register it first |
| Auth expired | Tell user to run `python ~/.claude/skills/notebooklm/scripts/run.py auth_manager.py reauth` |
| Rate limit | Tell user NotebookLM has a 50 queries/day limit on free accounts |
