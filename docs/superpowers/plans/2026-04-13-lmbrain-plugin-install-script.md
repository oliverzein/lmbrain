# LM-Brain Plugin — Install Script Plan

> **For agentic workers:** Use superpowers:subagent-driven-development to implement.

**Goal:** Create an `install.sh` that automates all setup steps so a user can install the LM-Brain plugin on a new machine with a single command.

**Architecture:** The plugin lives at `~/.claude/plugins/lmbrain/`. Installation must:
1. Copy the plugin directory to `~/.claude/plugins/lmbrain/`
2. Copy `upload_source.py` to the NotebookLM skill scripts directory
3. Register the plugin in `settings.json` (`extraKnownMarketplaces` + `enabledPlugins`)
4. Offer to run the NotebookLM skill's browser setup

**Existing files (plugin structure):**
```
plugins/lmbrain/
├── .claude-plugin/
│   ├── plugin.json
│   └── marketplace.json
├── skills/
│   └── lmbrain/
│       └── SKILL.md
├── scripts/
│   └── upload_source.py
├── hooks/
│   └── hooks.json
└── AGENTS.md
```

---

## File Map

| File | Action | Purpose |
|---|---|---|
| `plugins/lmbrain/install.sh` | Create | One-command installer for the plugin |
| `docs/lmbrain-plugin-installation.md` | Keep | User-facing manual installation guide (already exists) |

---

## Task 1: Write `install.sh`

**File:** `plugins/lmbrain/install.sh`

- [ ] **Step 1: Create the script**

```bash
#!/usr/bin/env bash
set -euo pipefail

PLUGIN_SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DEST="$HOME/.claude/plugins/lmbrain"
NOTEBOOKLM_SCRIPTS="$HOME/.claude/skills/notebooklm/scripts"
SETTINGS_FILE="$HOME/.claude/settings.json"

echo "🔧 Installing LM-Brain plugin..."

# ── Step 1: Validate prerequisites ────────────────────────────────────────

if [ ! -d "$NOTEBOOKLM_SCRIPTS" ]; then
  echo "❌ NotebookLM skill not found at $NOTEBOOKLM_SCRIPTS"
  echo "   Install it first: https://github.com/PleasPrompto/notebooklm-skill"
  exit 1
fi

if [ ! -f "$NOTEBOOKLM_SCRIPTS/run.py" ]; then
  echo "❌ NotebookLM skill is incomplete (run.py missing)"
  exit 1
fi

# ── Step 2: Copy plugin to ~/.claude/plugins/ ───────────────────────────────

echo "📦 Copying plugin → $PLUGIN_DEST/"
mkdir -p "$(dirname "$PLUGIN_DEST")"
if [ -d "$PLUGIN_DEST" ]; then
  echo "   ⚠️  Plugin already exists at $PLUGIN_DEST — updating..."
  rsync -av --delete "$PLUGIN_SOURCE/" "$PLUGIN_DEST/"
else
  cp -r "$PLUGIN_SOURCE" "$PLUGIN_DEST"
fi

# ── Step 3: Copy upload_source.py to NotebookLM scripts ───────────────────

echo "📋 Copying upload_source.py → $NOTEBOOKLM_SCRIPTS/"
cp "$PLUGIN_SOURCE/scripts/upload_source.py" "$NOTEBOOKLM_SCRIPTS/upload_source.py"

# ── Step 4: Register plugin in settings.json ───────────────────────────────

install_marketplace_config() {
  local config_entry
  config_entry=$(cat <<'JSON'
  "lmbrain": {
    "source": {
      "source": "directory",
      "path": "$HOME/.claude/plugins/lmbrain"
    }
  }
JSON
)

  if [ ! -f "$SETTINGS_FILE" ]; then
    echo "❌ settings.json not found at $SETTINGS_FILE"
    echo "   Create it first, then re-run this script."
    exit 1
  fi

  # Check if lmbrain already in extraKnownMarketplaces
  if grep -q '"lmbrain"' "$SETTINGS_FILE"; then
    echo "   ℹ️  lmbrain already in extraKnownMarketplaces — skipping"
  else
    echo "   📝 Adding lmbrain to extraKnownMarketplaces..."
    # Insert before the closing brace, handling trailing comma
    if grep -q '"extraKnownMarketplaces"' "$SETTINGS_FILE"; then
      # Use python for reliable JSON patching
      python3 - "$SETTINGS_FILE" <<'PYEOF'
import json, sys, os, re

settings_path = sys.argv[1]
with open(settings_path, 'r') as f:
    settings = json.load(f)

# Ensure all required keys exist
if 'extraKnownMarketplaces' not in settings:
    settings['extraKnownMarketplaces'] = {}
if 'enabledPlugins' not in settings:
    settings['enabledPlugins'] = {}

# Add lmbrain marketplace entry
settings['extraKnownMarketplaces']['lmbrain'] = {
    "source": {
        "source": "directory",
        "path": os.path.expanduser("~/.claude/plugins/lmbrain")
    }
}

# Enable the plugin
settings['enabledPlugins']['lmbrain@lmbrain'] = True

with open(settings_path, 'w') as f:
    json.dump(settings, f, indent=2)
print("   ✅ settings.json updated")
PYEOF
    else
      echo "   ⚠️  extraKnownMarketplaces not found in settings.json — will not auto-register"
    fi
  fi
}

install_marketplace_config

# ── Step 5: Trigger NotebookLM browser setup ───────────────────────────────

echo ""
echo "🌐 Setting up Patchright browser (first run)..."
if "$PLUGIN_DEST/.venv/bin/python" -m patchright install chrome &>/dev/null; then
  echo "   ✅ Chrome installed"
elif python3 -m patchright install chrome &>/dev/null; then
  echo "   ✅ Chrome installed (system python)"
else
  echo "   ⚠️  Chrome install failed — you may need to run manually:"
  echo "       python -m patchright install chrome"
fi

echo ""
echo "✅ LM-Brain plugin installed!"
echo ""
echo "Next steps:"
echo "  1. Restart Claude Code (or run /reload-plugins)"
echo "  2. Authenticate with NotebookLM: /notebooklm"
echo "  3. Register your notebook: \"Add this NotebookLM to my library: <your-url>\""
echo "  4. Test: /lmbrain recall"
```

- [ ] **Step 2: Make it executable**

```bash
chmod +x plugins/lmbrain/install.sh
```

- [ ] **Step 3: Test on current machine**

```bash
./plugins/lmbrain/install.sh
```

Expected: Plugin copies to `~/.claude/plugins/lmbrain/`, `upload_source.py` copies, settings.json updated, browser setup runs.

- [ ] **Step 4: Verify plugin loads**

```bash
/reload-plugins
/lmbrain recall
```

---

## Task 2: Update `install.sh` path reference in docs

The `docs/lmbrain-plugin-installation.md` currently says to copy files manually. After install.sh exists, update it to reference the script as the recommended approach.

- [ ] Add a **Method 3: Automated (Recommended)** section pointing to `install.sh`

---

## Task 3: Commit

```bash
git add plugins/lmbrain/install.sh
git add docs/lmbrain-plugin-installation.md
git commit -m "feat: add install.sh for one-command plugin deployment"
```
