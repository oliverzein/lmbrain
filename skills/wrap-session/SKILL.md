---
name: wrap-session
description: Synthesize the current Claude Code session into a structured markdown summary and upload it to LMBrain (NotebookLM) as a new source. Run at the end of a session to build project memory.
---

# /wrap-session — Save Session to LMBrain

Synthesizes the current session into a structured markdown document and uploads it to LMBrain as a new source. Run this at the end of any session to build your project memory.

## Prerequisites

Verify `upload_source.py` exists:
```
~/.claude/skills/notebooklm/scripts/upload_source.py
```
If missing, tell the user: "Run `./install.sh` from the LM-Brain project directory first."

Check `lmbrain` notebook is registered:
```bash
python ~/.claude/skills/notebooklm/scripts/run.py notebook_manager.py list
```
If `lmbrain` is absent, tell the user: "Run `/notebooklm` to register your LMBrain notebook first."

## Workflow

**Step 1: Synthesize the session**

Review the conversation and produce a markdown summary. Include only sections where something meaningful happened — omit empty sections entirely.

Title format: `# LMBrain Session — {cwd-basename} — {YYYY-MM-DD}`

Template (adaptive — omit unused sections):

```markdown
# LMBrain Session — {project} — {YYYY-MM-DD}

## Architecture
Key design decisions, components, patterns introduced or changed this session.

## Status
What was completed. What is in progress.

## Next Steps
Concrete todos for the next session. Open questions.

## Problems & Resolutions
Blockers encountered and whether they were resolved or remain open.

## Code Locations
Important files, functions, or modules touched (with one-line purpose each).
```

**Step 2: Save to temp file**

Save the summary to `/tmp/lmbrain-{project}-{YYYY-MM-DD}.md`.

Replace `{project}` with the CWD basename (e.g., if CWD is `/home/user/my-app`, use `my-app`).
Replace `{YYYY-MM-DD}` with today's date.

**Step 3: Upload to LMBrain**

```bash
# Replace {project} with CWD basename and {YYYY-MM-DD} with today's date before running
python ~/.claude/skills/notebooklm/scripts/run.py upload_source.py \
  --file /tmp/lmbrain-{project}-{YYYY-MM-DD}.md \
  --notebook-id lmbrain
```

**Step 4: Report outcome**

If upload succeeds:
> "Session saved to LMBrain: [one-line summary of what was stored]"

If upload fails:
> "Upload failed. Your summary is saved at `/tmp/lmbrain-{project}-{YYYY-MM-DD}.md` — you can upload it manually to NotebookLM."

## Error Handling

| Scenario | Response |
|---|---|
| `upload_source.py` not found | Tell user to run `./install.sh` from the LM-Brain project directory |
| `lmbrain` notebook not in library | Tell user to run `/notebooklm` to register it first |
| Auth expired | Tell user to run `python ~/.claude/skills/notebooklm/scripts/run.py auth_manager.py reauth` |
| Upload fails | Keep temp file, report its path for manual upload |
