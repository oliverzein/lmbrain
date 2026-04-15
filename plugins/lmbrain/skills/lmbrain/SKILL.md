---
name: lmbrain
description: Session knowledge manager for Claude Code projects. Use /lmbrain wrap to save the session to LMBrain (NotebookLM), or /lmbrain recall to retrieve project context at session start.
---

# /lmbrain — Session Knowledge Manager

Manage session memory for Claude Code projects using LMBrain (NotebookLM).

## First-Time Setup

**Clone the LM-Brain repo, then run `./install.sh`** from the `plugins/lmbrain/` directory:

```bash
git clone https://github.com/YourUsername/lmbrain.git
cd lmbrain/plugins/lmbrain
./install.sh
```

**Run `./install.sh` first.** This script handles:
- Copying the plugin to `~/.claude/plugins/lmbrain/`
- Copying `upload_source.py` to `~/.claude/skills/notebooklm/scripts/`
- Adding the plugin to `extraKnownMarketplaces` and `enabledPlugins` in `~/.claude/settings.json`
- Setting up the Patchright browser

If you prefer manual setup, see `docs/lmbrain-plugin-installation.md`.

### Prerequisites

Before `/lmbrain` commands will work:

1. **Claude Code** installed
2. **Python 3.10+** with `venv` module (on Ubuntu/Debian: `sudo apt install python3-venv`)
3. **NotebookLM skill** installed at `~/.claude/skills/notebooklm/`
   - Install: [github.com/PleasPrompto/notebooklm-skill](https://github.com/PleasPrompto/notebooklm-skill)
4. **Patchright browser** — auto-installed by NotebookLM skill on first run
   - If auto-install fails: `cd ~/.claude/skills/notebooklm && source .venv/bin/activate && python -m patchright install chrome`
5. **`lmbrain` notebook registered** in NotebookLM:
   - Create a new notebook at [notebooklm.google.com](https://notebooklm.google.com)
   - In Claude Code, say: `Add this NotebookLM to my library: https://notebooklm.google.com/notebook/YOUR_NOTEBOOK_ID`
   - Or manually: `/notebooklm add --name lmbrain --id YOUR_NOTEBOOK_ID`
6. **NotebookLM authentication** valid — run `/notebooklm` and complete the browser auth flow (grant Google account access when prompted)

### Verify Setup

```bash
python3 ~/.claude/skills/notebooklm/scripts/run.py ask_question.py \
  --question "test" --notebook-id lmbrain
```
If this returns an answer (even "no sources"), the setup is complete.

---

## Commands

### /lmbrain wrap

Synthesizes the current session into a structured markdown document and uploads it to LMBrain as a new source. Run at the end of any session to build project memory.

**Step 1: Synthesize the session**

Review the conversation and produce a markdown summary.

Title format: `# LMBrain Session — {project} — {YYYY-MM-DD}`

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

Save to `/tmp/lmbrain-{project}-{YYYY-MM-DD}.md`

**Step 3: Upload**

```bash
python3 ~/.claude/skills/notebooklm/scripts/run.py upload_source.py \
  --file /tmp/lmbrain-{project}-{YYYY-MM-DD}.md \
  --notebook-id lmbrain
```

**Step 4: Report**

If success: "Session saved to LMBrain: [one-line summary]"
If failure: "Upload failed. Summary at `/tmp/lmbrain-{project}-{YYYY-MM-DD}.md` for manual upload."

### /lmbrain recall

Queries LMBrain for stored knowledge about the current project. Run at session start to restore context.

**Step 1: Query LMBrain**

```bash
python3 ~/.claude/skills/notebooklm/scripts/run.py ask_question.py \
  --question "What is the current architecture, status, next steps, and any open problems for the {project} project? Cite the most recent session entries." \
  --notebook-id lmbrain
```

**Step 2: Present context**

Display as structured project context.

If answer is empty or fewer than 20 words: "LMBrain has no sessions for this project yet. Run `/lmbrain wrap` at end of session to start building memory."

## Error Handling

| Scenario | Response |
|---|---|
| Script not found | Verify notebooklm skill is installed |
| Notebook not registered | Run `/notebooklm` to register |
| Auth expired | Re-authenticate with NotebookLM |
| Upload fails | Keep temp file, report path for manual upload |
