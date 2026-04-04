#!/usr/bin/env bash
set -eu

NOTEBOOKLM_SCRIPTS="$HOME/.claude/skills/notebooklm/scripts"
SKILL_DEST="$HOME/.claude/skills/lmbrain"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🔧 Installing LMBrain skill..."

# Check notebooklm skill exists
if [ ! -d "$NOTEBOOKLM_SCRIPTS" ]; then
  echo "❌ notebooklm skill not found at $NOTEBOOKLM_SCRIPTS"
  echo "   Install the notebooklm skill via Claude Code plugins first."
  exit 1
fi

if [ ! -f "$SCRIPT_DIR/scripts/upload_source.py" ]; then
  echo "❌ scripts/upload_source.py not found in $SCRIPT_DIR"
  echo "   Make sure you're running this from the LM-Brain project directory."
  exit 1
fi
if [ ! -f "$SCRIPT_DIR/SKILL.md" ]; then
  echo "❌ SKILL.md not found in $SCRIPT_DIR"
  echo "   Make sure you're running this from the LM-Brain project directory."
  exit 1
fi

# Copy upload_source.py into notebooklm scripts
echo "📋 Copying upload_source.py → $NOTEBOOKLM_SCRIPTS/"
cp "$SCRIPT_DIR/scripts/upload_source.py" "$NOTEBOOKLM_SCRIPTS/upload_source.py"

# Deploy SKILL.md to ~/.claude/skills/lmbrain/
echo "📋 Deploying skill → $SKILL_DEST/"
mkdir -p "$SKILL_DEST"
cp "$SCRIPT_DIR/SKILL.md" "$SKILL_DEST/SKILL.md"

echo "✅ LMBrain skill installed!"
echo "   Run /wrap-session or /recall-session in any Claude Code session."
