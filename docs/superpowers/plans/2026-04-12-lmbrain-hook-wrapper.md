# LMBrain Plugin — Hook & Wrapper Script Implementation Plan

> Status: **Blocked** — session content is not accessible to external hooks

## Context

The PreCompact hook fires but doesn't actually save session content to LMBrain. The current hook command:

```bash
python3 ~/.claude/plugins/lmbrain/scripts/upload_source.py --file "$TMPFILE" --notebook-id lmbrain
```

This reads from `$TMPFILE` but the file is never created — no session synthesis happens.

---

## Blocker: Session Content is Not Accessible

**Finding:** Session transcript/conversation content is NOT written to disk. The session JSON files in `~/.claude/sessions/` only contain metadata (pid, sessionId, cwd, startedAt, kind, entrypoint) — no message history.

This means external scripts (PreCompact hooks) **cannot** synthesize session content because there's no transcript file to read.

**What options exist:**

### Option A: Claude Code Writes Summary Before Compact (requires Claude Code feature)
The hook could prompt Claude to write session content to a temp file before compaction. But this requires Claude Code to internally handle the synthesis — external scripts can't do it.

### Option B: Use Internal Session Capture
Claude Code's `autoMemory` and `autoDream` features capture content, but they operate on auto-memory directory, not accessible transcript files.

### Option C: Manual `/lmbrain wrap` at End of Session
User runs the skill manually at end of session. The PreCompact hook is not viable for auto-saving.

### Option D: Re-architect — Hook Prompts Claude to Self-Summarize
The PreCompact hook could invoke Claude via a prompt/agent to synthesize and save the session. This would work but adds complexity.

---

## Task 1: Create `wrap_session.py` wrapper script

**File:** `plugins/lmbrain/scripts/wrap_session.py`

Synthesizes the current session and uploads to LMBrain. **Problem:** Cannot access session content externally.

**For now, implement with placeholder synthesis:**

```python
#!/usr/bin/env python3
"""
Wrap the current Claude Code session and upload to LMBrain.
"""
import argparse
import subprocess
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description='Wrap session to LMBrain')
    parser.add_argument('--project', default=Path.cwd().name)
    parser.add_argument('--date', default=date.today().isoformat())
    args = parser.parse_args()

    tmpfile = f"/tmp/lmbrain-{args.project}-{args.date}.md"

    # TODO: Session content is not accessible externally
    # For now, create placeholder or require content via stdin
    content = f"# LMBrain Session — {args.project} — {args.date}\n\n[Session content not accessible from hook]"
    Path(tmpfile).write_text(content)

    # Upload
    result = subprocess.run([
        'python3', '~/.claude/plugins/lmbrain/scripts/upload_source.py',
        '--file', tmpfile, '--notebook-id', 'lmbrain'
    ], capture_output=True)
    print(result.stdout.decode())
    return result.returncode
```

**Open question:** How to access session content for real synthesis?

---

## Task 2: Update PreCompact hook

**File:** `plugins/lmbrain/hooks/hooks.json`

Replace current command with the wrapper:

```bash
python3 ~/.claude/plugins/lmbrain/scripts/wrap_session.py && echo '{"systemMessage": "Session saved to LMBrain"}' || echo '{"systemMessage": "LMBrain wrap failed - continuing without save"}'
```

---

## Next Steps

1. **Confirm with user:** Should we proceed with placeholder (no real session synthesis), or switch to manual `/lmbrain wrap` approach?
2. **If placeholder:** Accept that PreCompact hook will upload placeholder content
3. **If real synthesis needed:** Requires deeper investigation of Claude Code's internal session capture mechanisms
