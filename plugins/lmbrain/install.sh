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

# ── Step 2: Copy plugin to ~/.claude/plugins/ ───────────────────────────

echo "📦 Copying plugin → $PLUGIN_DEST/"
mkdir -p "$(dirname "$PLUGIN_DEST")"
if [ -d "$PLUGIN_DEST" ]; then
  echo "   ⚠️  Plugin already exists — updating..."
  rsync -av --delete "$PLUGIN_SOURCE/" "$PLUGIN_DEST/"
else
  cp -r "$PLUGIN_SOURCE" "$PLUGIN_DEST"
fi

# ── Step 3: Copy upload_source.py to NotebookLM scripts ───────────────────

echo "📋 Copying upload_source.py → $NOTEBOOKLM_SCRIPTS/"
cp "$PLUGIN_SOURCE/scripts/upload_source.py" "$NOTEBOOKLM_SCRIPTS/upload_source.py"

# ── Step 4: Register plugin in settings.json ───────────────────────────────

install_marketplace_config() {
  if [ ! -f "$SETTINGS_FILE" ]; then
    echo "   📝 settings.json not found — creating minimal config..."
    mkdir -p "$(dirname "$SETTINGS_FILE")"
    echo '{"extraKnownMarketplaces":{},"enabledPlugins":{}}' > "$SETTINGS_FILE"
    echo "   ✅ Created $SETTINGS_FILE"
  fi

  # Check if lmbrain already in extraKnownMarketplaces
  if grep -q '"lmbrain"' "$SETTINGS_FILE"; then
    echo "   ℹ️  lmbrain already in extraKnownMarketplaces — skipping"
  else
    echo "   📝 Adding lmbrain to extraKnownMarketplaces and enabledPlugins..."
    python3 - "$SETTINGS_FILE" <<'PYEOF'
import json, sys, os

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
  fi
}

install_marketplace_config

# ── Step 5: Trigger NotebookLM browser setup ─────────────────────────────

echo ""
echo "🌐 Setting up Patchright browser (first run)..."
if "$PLUGIN_DEST/.venv/bin/python" -m patchright install chrome &>/dev/null; then
  echo "   ✅ Chrome installed"
elif python3 -m patchright install chrome &>/dev/null; then
  echo "   ✅ Chrome installed (system python)"
else
  echo "   ⚠️  Chrome install failed — you may need to run manually:"
  echo "       cd ~/.claude/skills/notebooklm && source .venv/bin/activate"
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
