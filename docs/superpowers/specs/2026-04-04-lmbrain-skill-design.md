# LMBrain Skill — Design Spec
**Date:** 2026-04-04

## Overview

A Claude Code skill that acts as a knowledge manager between an ongoing Claude Code session and Google NotebookLM (LMBrain notebook). It provides two slash commands:

- `/wrap-session` — synthesizes the current session into a structured markdown summary and uploads it to LMBrain as a new source
- `/recall-session` — queries LMBrain for project context (architecture, status, next steps, etc.)

## Architecture

### File Structure

```
~/.claude/skills/lmbrain/          ← developed in LM-Brain project, deployed here
  SKILL.md                         ← skill definition (triggers, workflow, commands)

~/.claude/skills/notebooklm/scripts/
  upload_source.py                 ← NEW: browser-automates uploading text to NotebookLM
                                      (copied from LM-Brain/scripts/ during install)
```

### Development Location

The skill is developed and versioned in:
```
/home/oliverzein/Dokumente/Daten/Development/vscode/ai/Skills/LM-Brain/
  SKILL.md
  scripts/
    upload_source.py
  install.sh                       ← copies upload_source.py to notebooklm/scripts/
                                      and deploys SKILL.md to ~/.claude/skills/lmbrain/
```

### Dependencies

- `notebooklm` skill must be installed at `~/.claude/skills/notebooklm/`
- Auth must be set up via `python scripts/run.py auth_manager.py setup`
- LMBrain notebook must be registered: `python scripts/run.py notebook_manager.py add ...`

## Components

### SKILL.md

Defines:
- Trigger conditions: `/wrap-session`, `/recall-session`
- Project identification: CWD basename
- Workflow instructions for each command (see Data Flow below)
- Error handling guidance

### upload_source.py

New Python script added to `~/.claude/skills/notebooklm/scripts/`.

**Interface:**
```bash
python scripts/run.py upload_source.py --file <path> --notebook-id <id>
# or
python scripts/run.py upload_source.py --text "<content>" --notebook-id <id>
```

**Behavior:**
1. Opens the NotebookLM notebook URL in a headless browser (using saved auth state)
2. Navigates to "Add source" → "Paste text"
3. Pastes the file content or provided text
4. Confirms the source is added
5. Closes browser

## Data Flow

### /wrap-session

1. Claude reads the conversation and synthesizes a markdown summary (adaptive — only includes sections relevant to what happened in the session)
2. Summary is saved to `/tmp/lmbrain-{project}-{YYYY-MM-DD}.md`
3. `upload_source.py` is invoked via the notebooklm venv:
   ```bash
   python ~/.claude/skills/notebooklm/scripts/run.py upload_source.py \
     --file /tmp/lmbrain-{project}-{date}.md \
     --notebook-id lmbrain
   ```
4. Script uploads the content as a new source to LMBrain
5. Claude confirms success with a one-line summary of what was stored

### /recall-session

1. Claude reads CWD basename as the project name
2. Calls `ask_question.py`:
   ```bash
   python ~/.claude/skills/notebooklm/scripts/run.py ask_question.py \
     --question "What is the current architecture, status, next steps, and any open problems for the {project} project?" \
     --notebook-id lmbrain
   ```
3. Claude displays the structured answer as session context

## Session Summary Format

Generated adaptively by Claude — sections omitted if nothing relevant happened:

```markdown
# LMBrain Session — {project} — {YYYY-MM-DD}

## Architecture
Key design decisions, components, patterns introduced or changed.

## Status
What was completed this session. What remains in progress.

## Next Steps
Concrete todos and planned work for the next session.

## Problems & Resolutions
Blockers encountered and how they were resolved (or left open).

## Code Locations
Important files, functions, or modules touched (with brief purpose).
```

The title includes project name + date so multiple sessions stack as individually searchable sources in NotebookLM, allowing Gemini to synthesize across sessions when queried.

## Error Handling

| Scenario | Behavior |
|---|---|
| `notebooklm` skill not installed | Print clear error with install instructions, halt |
| Browser upload fails | Keep temp file at `/tmp/`, tell user exact path to upload manually |
| `lmbrain` notebook not in library | Prompt user to run `/notebooklm` to register it first |
| Auth expired | Prompt user to run `auth_manager.py reauth` |

## Installation

```bash
# From LM-Brain project directory:
./install.sh
```

`install.sh` performs:
1. `cp scripts/upload_source.py ~/.claude/skills/notebooklm/scripts/`
2. `cp -r . ~/.claude/skills/lmbrain/` (deploys SKILL.md and skill assets)

## Success Criteria

- `/wrap-session` produces a source visible in the LMBrain notebook on notebooklm.google.com
- `/recall-session` returns grounded, project-specific answers citing stored sessions
- Errors are recoverable — the summary file is never silently lost
- No changes to the existing `notebooklm` skill behavior
