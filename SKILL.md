---
name: lmbrain
description: Session knowledge manager for Claude Code projects. Use /wrap-session to store the current session's knowledge in LMBrain (NotebookLM), and /recall-session to retrieve project context at the start of a new session.
---

# LMBrain — Session Knowledge Manager

Bridges Claude Code sessions and LMBrain (Google NotebookLM). Stores session knowledge as a new source after each session, and retrieves it at the start of the next.

## When to Use

Trigger when user says:
- `/wrap-session` — end of session, want to store knowledge
- `/recall-session` — start of session, want to retrieve project context
- "save session to LMBrain", "store this session", "what does LMBrain know about this project"

## Prerequisites

The `notebooklm` skill must be installed and `upload_source.py` must exist:

```
~/.claude/skills/notebooklm/scripts/upload_source.py
```

If missing, tell the user: "Run `./install.sh` from the LM-Brain project directory first."

The `lmbrain` notebook must be registered in the notebooklm library. Check with:
```bash
python ~/.claude/skills/notebooklm/scripts/run.py notebook_manager.py list
```
If `lmbrain` does not appear in the list, tell the user: "Run `/notebooklm` to register your LMBrain notebook first."

---

## /wrap-session

### What it does
Synthesizes the current session into a structured markdown document and uploads it to LMBrain as a new source.

### Workflow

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

---

## /recall-session

### What it does
Queries LMBrain for current project context — architecture, status, next steps, and open problems.

### Workflow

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

Display the answer as structured project context. If `ask_question.py` exits with a non-zero code, prints "Failed to get answer", or returns fewer than 20 words of actual content, treat it as an empty answer and tell the user:
> "LMBrain has no sessions stored for this project yet. Run `/wrap-session` at the end of a session to start building your project memory."

---

## Error Handling

| Scenario | Response |
|---|---|
| `upload_source.py` not found at `~/.claude/skills/notebooklm/scripts/` | Tell user to run `./install.sh` from the LM-Brain project directory |
| `lmbrain` notebook not in library | Tell user to run `/notebooklm` to register the notebook first |
| Auth expired (redirected to Google login) | Tell user to run `python ~/.claude/skills/notebooklm/scripts/run.py auth_manager.py reauth` |
| Upload browser automation fails | Keep temp file, report its path for manual upload |
| Rate limit on recall query | Tell user NotebookLM has a 50 queries/day limit on free accounts |
