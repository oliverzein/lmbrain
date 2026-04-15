# LMBrain Plugin — Auto-Wrap Before Compact Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Package the `wrap-session` skill as a Claude Code plugin and add a `PreCompact` hook that automatically runs `wrap-session` before Claude Code compacts the context window.

**Architecture:** Create a new plugin `lmbrain` in `~/.claude/plugins/` with a proper `.claude-plugin/` structure and `marketplace.json`. Convert `wrap-session` from a standalone skill into a plugin-contained skill. Add a `PreCompact` hook in `settings.json` that invokes the upload script via shell command before every compact (manual or auto).

**Tech Stack:** Claude Code plugin format (`.claude-plugin/marketplace.json`), `settings.json` hooks, Python/bash wrapper script.

---

## File Map

| File | Action | Purpose |
|---|---|---|
| `~/.claude/plugins/lmbrain/.claude-plugin/marketplace.json` | Create | Plugin marketplace manifest |
| `~/.claude/plugins/lmbrain/.claude-plugin/manifest.json` | Create | Plugin metadata, hooks, skills |
| `~/.claude/plugins/lmbrain/AGENTS.md` | Create | Plugin agent instructions |
| `~/.claude/plugins/lmbrain/skills/wrap-session/SKILL.md` | Create | wrap-session skill definition |
| `~/.claude/plugins/lmbrain/skills/recall-session/SKILL.md` | Create | recall-session skill definition |
| `~/.claude/settings.json` | Modify | Add PreCompact hook + permissions |

---

## Task 1: Create plugin directory structure

**Files:**
- Create: `~/.claude/plugins/lmbrain/.claude-plugin/marketplace.json`
- Create: `~/.claude/plugins/lmbrain/.claude-plugin/manifest.json`
- Create: `~/.claude/plugins/lmbrain/AGENTS.md`

- [ ] **Step 1: Create plugin root and .claude-plugin directory**

```bash
mkdir -p ~/.claude/plugins/lmbrain/.claude-plugin
mkdir -p ~/.claude/plugins/lmbrain/skills/wrap-session
mkdir -p ~/.claude/plugins/lmbrain/skills/recall-session
```

- [ ] **Step 2: Write marketplace.json**

```json
{
  "plugins": [
    {
      "name": "lmbrain",
      "source": {
        "source": "file",
        "path": "./"
      },
      "description": "Session knowledge manager - auto-saves to NotebookLM before compact",
      "version": "1.0.0"
    }
  ]
}
```

- [ ] **Step 3: Write manifest.json**

```json
{
  "name": "lmbrain",
  "version": "1.0.0",
  "description": "Auto-wrap sessions to LMBrain (NotebookLM) before compaction",
  "owner": {
    "name": "Oliver Zein"
  },
  "skills": [
    {
      "name": "wrap-session",
      "path": "./skills/wrap-session"
    },
    {
      "name": "recall-session",
      "path": "./skills/recall-session"
    }
  ]
}
```

- [ ] **Step 4: Write AGENTS.md**

```markdown
# LMBrain Plugin

This plugin provides automatic session wrapping to LMBrain (NotebookLM).

## Skills
- `/wrap-session` - Manually synthesize and upload the current session
- `/recall-session` - Retrieve project context from LMBrain

## Hooks
- PreCompact hook automatically runs `/wrap-session` before context compaction

Do not edit manually.
```

---

## Task 2: Copy skill definitions into plugin

**Files:**
- Create: `~/.claude/plugins/lmbrain/skills/wrap-session/SKILL.md`
- Create: `~/.claude/plugins/lmbrain/skills/recall-session/SKILL.md`

- [ ] **Step 1: Copy existing SKILL.md files into plugin structure**

```bash
cp ~/.claude/skills/wrap-session/SKILL.md ~/.claude/plugins/lmbrain/skills/wrap-session/
cp ~/.claude/skills/recall-session/SKILL.md ~/.claude/plugins/lmbrain/skills/recall-session/
```

Note: The existing skills in `~/.claude/skills/` remain as standalone fallbacks. The plugin takes precedence when enabled.

---

## Task 3: Configure PreCompact hook via update-config skill

**Files:**
- Modify: `~/.claude/settings.json` (add PreCompact hook + required permissions)

- [ ] **Step 1: Read existing settings.json**

Read `~/.claude/settings.json` to determine current hooks and permissions state.

- [ ] **Step 2: Merge PreCompact hook**

Add to `hooks` section:

```json
{
  "hooks": {
    "PreCompact": [
      {
        "matcher": "auto|manual",
        "hooks": [
          {
            "type": "command",
            "command": "PROJECT=$(basename $(pwd)); DATE=$(date +%Y-%m-%d); TMPFILE=/tmp/lmbrain-${PROJECT}-${DATE}.md; python3 ~/.claude/skills/notebooklm/scripts/run.py upload_source.py --file \"$TMPFILE\" --notebook-id lmbrain 2>&1 | tail -1 && echo '{\"systemMessage\": \"Session saved to LMBrain\"}' || echo '{\"systemMessage\": \"LMBrain wrap failed - continuing without save\"}'",
            "timeout": 90,
            "statusMessage": "Saving session to LMBrain..."
          }
        ]
      }
    ]
  }
}
```

- [ ] **Step 3: Merge required permissions**

Add to `permissions.allow`:

```json
"Bash(python3 ~/.claude/skills/notebooklm/scripts/run.py upload_source.py --file * --notebook-id lmbrain)"
```

**Important:** Merge with existing arrays — don't replace.

- [ ] **Step 4: Validate JSON syntax**

```bash
jq -e '.hooks.PreCompact[] | select(.matcher == "auto|manual") | .hooks[] | select(.type == "command") | .command' ~/.claude/settings.json
```

Exit 0 + prints your command = correct. Exit 4 = matcher doesn't match. Exit 5 = malformed JSON.

---

## Task 4: Verify the hook fires correctly

- [ ] **Step 1: Pipe-test the hook command with synthesized stdin**

```bash
PROJECT=$(basename $(pwd))
DATE=$(date +%Y-%m-%d)
TMPFILE=/tmp/lmbrain-${PROJECT}-${DATE}.md
python3 ~/.claude/skills/notebooklm/scripts/run.py upload_source.py --file "$TMPFILE" --notebook-id lmbrain 2>&1 | tail -1
```

Expected: Output ends with `✅ Source 'lmbrain-LM-Brain-2026-04-12' uploaded successfully!`

- [ ] **Step 2: Verify JSON output format works**

```bash
PROJECT=$(basename $(pwd))
DATE=$(date +%Y-%m-%d)
TMPFILE=/tmp/lmbrain-${PROJECT}-${DATE}.md
python3 ~/.claude/skills/notebooklm/scripts/run.py upload_source.py --file "$TMPFILE" --notebook-id lmbrain 2>&1 | tail -1
echo '{"systemMessage": "Session saved to LMBrain"}' | jq .
```

Both should succeed without errors.

- [ ] **Step 3: Enable the plugin**

Add to `enabledPlugins` in settings.json:

```json
"enabledPlugins": {
  "lmbrain@local": true
}
```

Or via the `/plugins` UI.

---

## Self-Review Checklist

**1. Spec coverage:** Can you point to a task that implements each requirement?
- [x] Plugin structure created
- [x] wrap-session and recall-session skills bundled
- [x] PreCompact hook configured in settings.json
- [x] Required permissions added

**2. Placeholder scan:** No "TBD", "TODO", or "implement later" found.

**3. Type consistency:** N/A — this is a configuration-only task, no code changes.

---

## Execution Options

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** — Execute tasks in this session using `executing-plans`, batch execution with checkpoints

Which approach?
