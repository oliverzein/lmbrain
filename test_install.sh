#!/usr/bin/env bash
set -euo pipefail
#
# test_install.sh — Validate LM-Brain plugin install.sh in a fresh container
#
# Usage:
#   docker run -it --rm \
#     -v $(pwd):/lm-brain \
#     ubuntu:24.04 \
#     bash /lm-brain/test_install.sh
#

set -x  # Print commands as they run

LM_BRAIN="/lm-brain/plugins/lmbrain"
NOTEBOOKLM_SCRIPTS="/root/.claude/skills/notebooklm/scripts"
SETTINGS_FILE="/root/.claude/settings.json"

# ── 1. Install prerequisites ──────────────────────────────────────────────────
apt update
apt install -y python3 python3-venv git rsync curl

# ── 2. Create fake NotebookLM skill structure ────────────────────────────────
mkdir -p "$NOTEBOOKLM_SCRIPTS"
echo "# Placeholder" > "$NOTEBOOKLM_SCRIPTS/run.py"

# ── 3. Clear any prior plugin install ──────────────────────────────────────
rm -rf /root/.claude/plugins/lmbrain
rm -f "$SETTINGS_FILE"

# ── 4. Run install.sh ───────────────────────────────────────────────────────
bash "$LM_BRAIN/install.sh"

# ── 5. Validate outputs ────────────────────────────────────────────────────
PASS=0
FAIL=0

validate() {
  local label="$1"
  local check="$2"
  if eval "$check"; then
    echo "  ✅ $label"
    ((PASS++))
  else
    echo "  ❌ $label"
    ((FAIL++))
  fi
}

echo ""
echo "─── Validation ───"

# Plugin directory exists
validate "Plugin directory created"      "[ -d /root/.claude/plugins/lmbrain ]"

# Plugin subdirectories
validate "SKILL.md present"              "[ -f /root/.claude/plugins/lmbrain/skills/lmbrain/SKILL.md ]"
validate "upload_source.py present"      "[ -f /root/.claude/plugins/lmbrain/scripts/upload_source.py ]"
validate "hooks.json present"            "[ -f /root/.claude/plugins/lmbrain/hooks/hooks.json ]"
validate "AGENTS.md present"              "[ -f /root/.claude/plugins/lmbrain/AGENTS.md ]"

# .claude-plugin files
validate ".claude-plugin/plugin.json"     "[ -f /root/.claude/plugins/lmbrain/.claude-plugin/plugin.json ]"
validate ".claude-plugin/marketplace.json" "[ -f /root/.claude/plugins/lmbrain/.claude-plugin/marketplace.json ]"

# upload_source.py copied to NotebookLM scripts
validate "upload_source.py in NotebookLM" "[ -f $NOTEBOOKLM_SCRIPTS/upload_source.py ]"

# settings.json created and correct
validate "settings.json created"         "[ -f $SETTINGS_FILE ]"
validate "lmbrain in extraKnownMarketplaces" \
  "grep -q 'lmbrain' $SETTINGS_FILE && grep -q 'directory' $SETTINGS_FILE"
validate "lmbrain@lmbrain enabled"        "grep -q 'lmbrain@lmbrain.*true' $SETTINGS_FILE"

# install.sh is executable
validate "install.sh is executable"      "[ -x $LM_BRAIN/install.sh ]"

# ── Summary ────────────────────────────────────────────────────────────────
echo ""
echo "─── Result ───"
echo "  Passed: $PASS"
echo "  Failed: $FAIL"
echo ""

if [ "$FAIL" -eq 0 ]; then
  echo "✅ All checks passed — install.sh is working correctly!"
  exit 0
else
  echo "❌ $FAIL check(s) failed"
  exit 1
fi
