# LM-Brain Plugin Installation Guide

This guide covers how to install the LM-Brain plugin on a new or existing Claude Code installation.

## Prerequisites

Before installing LM-Brain, ensure the target machine has:

1. **Claude Code** installed and functional
2. **Python 3.10+** with `venv` module
3. **NotebookLM skill** installed at `~/.claude/skills/notebooklm/`
   - Installation: [github.com/PleasPrompto/notebooklm-skill](https://github.com/PleasPrompto/notebooklm-skill)
4. **Patchright browser** (auto-installed by NotebookLM skill)
5. **NotebookLM authentication** valid (run `/notebooklm` to authenticate)
6. A **NotebookLM notebook** registered (notebook ID: `lmbrain`)

---

## Method 1: Directory Copy

### Step 1: Copy the Plugin Directory

Transfer the plugin to the target machine. For example, using rsync over SSH:

```bash
rsync -av ~/.claude/plugins/lmbrain/ user@target-machine:~/.claude/plugins/
```

Or manually copy the folder via USB, shared drive, etc.

The plugin lives at:

```
~/.claude/plugins/lmbrain/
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

> **Important:** The `scripts/upload_source.py` from the plugin must also be copied to your NotebookLM skill installation:
> ```bash
> cp ~/.claude/plugins/lmbrain/scripts/upload_source.py ~/.claude/skills/notebooklm/scripts/upload_source.py
> ```
```

### Step 2: Register in `settings.json`

Open your Claude Code settings file:

```bash
nano ~/.claude/settings.json
```

Add the plugin to `extraKnownMarketplaces`:

```json
"extraKnownMarketplaces": {
  "lmbrain": {
    "source": {
      "source": "directory",
      "path": "/home/YOUR_USER/.claude/plugins/lmbrain"
    }
  }
}
```

> **Note:** Adjust the path to match where you placed the plugin directory on this machine.

### Step 3: Enable the Plugin

In the same `settings.json`, add to `enabledPlugins`:

```json
"enabledPlugins": {
  "lmbrain@lmbrain": true
}
```

### Step 4: Reload Plugins

Run in Claude Code:

```
/reload-plugins
```

Or restart Claude Code entirely.

### Step 5: Verify Installation

Run:

```
/lmbrain recall
```

If you see project context returned, the plugin is active. If you see "no sessions yet", the plugin is installed but no memory has been recorded yet — run `/lmbrain wrap` at the end of a session to start.

---

## Method 2: Git Repository

### Step 1: Push Plugin to GitHub

From your source machine:

```bash
cd ~/.claude/plugins/lmbrain
git init
git add .
git commit -m "Initial LM-Brain plugin"
git remote add origin https://github.com/YOUR_USERNAME/lmbrain-plugin.git
git push -u origin main
```

### Step 2: Clone on Target Machine

```bash
git clone https://github.com/YOUR_USERNAME/lmbrain-plugin.git ~/.claude/plugins/lmbrain
```

### Step 3: Register in `settings.json`

Add to `extraKnownMarketplaces`:

```json
"extraKnownMarketplaces": {
  "lmbrain": {
    "source": {
      "source": "github",
      "repo": "YOUR_USERNAME/lmbrain-plugin"
    }
  }
}
```

### Step 4: Enable and Reload

```json
"enabledPlugins": {
  "lmbrain@lmbrain": true
}
```

Then run `/reload-plugins` or restart Claude Code.

---

## Method 3: Automated Install Script (Recommended)

The `install.sh` script automates all setup steps:

```bash
git clone https://github.com/YOUR_USERNAME/lmbrain.git
cd lmbrain/plugins/lmbrain
./install.sh
```

Then restart Claude Code (or run `/reload-plugins`) and [authenticate with NotebookLM](#notebooklm-notebook-setup).

### What install.sh does

1. Validates NotebookLM skill is present
2. Copies plugin to `~/.claude/plugins/lmbrain/`
3. Copies `upload_source.py` to `~/.claude/skills/notebooklm/scripts/`
4. Creates `~/.claude/settings.json` if missing, then adds `extraKnownMarketplaces` and `enabledPlugins` entries
5. Attempts Patchright Chrome installation

---

## Patchright Browser Installation

The NotebookLM skill uses **Patchright** (a Playwright fork) to control a browser. Browser installation is automatic but can be done manually if needed.

### Automatic (Recommended)

The NotebookLM skill installs the browser automatically when you first run any script via `run.py`:

```bash
python3 ~/.claude/skills/notebooklm/scripts/run.py --help
```

This triggers the setup sequence which:
1. Creates a virtual environment at `~/.claude/skills/notebooklm/.venv`
2. Installs Python dependencies
3. Runs `patchright install chrome`

### Manual Install

If the automatic install fails, run manually:

```bash
cd ~/.claude/skills/notebooklm
source .venv/bin/activate
python -m patchright install chrome
```

> **Note:** Chrome (not Chromium) is required for reliability and consistent browser fingerprinting.

### Verify Browser Installation

```bash
python3 ~/.claude/skills/notebooklm/scripts/run.py auth_manager.py status
```

If the browser is installed, you should see authentication status without "browser not found" errors.

---

## NotebookLM Notebook Setup

Before using LM-Brain, you need a NotebookLM notebook with the ID `lmbrain` registered in the NotebookLM skill library.

### Option A: Create a New Notebook

1. Go to [notebooklm.google.com](https://notebooklm.google.com)
2. Click **New Notebook** (or **+**)
3. Name it `lmbrain` (or any name you prefer)
4. Copy the notebook URL — it will look like:
   ```
   https://notebooklm.google.com/notebook/bbdec2de-6018-4d65-b5df-37a37f33c59d
   ```
5. Copy the **notebook ID** from the URL (the long hex string after `/notebook/`)
6. Run in Claude Code:
   ```
   /notebooklm add --name lmbrain --id YOUR_NOTEBOOK_ID
   ```
   Or if the skill uses a library file, add it to `~/.claude/skills/notebooklm/data/notebooks.json`:
   ```json
   {
     "lmbrain": {
       "id": "bbdec2de-6018-4d65-b5df-37a37f33c59d",
       "url": "https://notebooklm.google.com/notebook/bbdec2de-6018-4d65-b5df-37a37f33c59d"
     }
   }
   ```

### Option B: Use an Existing Notebook

1. Open your existing NotebookLM notebook at [notebooklm.google.com](https://notebooklm.google.com)
2. Copy the notebook URL
3. Extract the notebook ID from the URL
4. Register it with the ID `lmbrain` using:
   ```
   /notebooklm add --name lmbrain --id YOUR_NOTEBOOK_ID
   ```
   Or update `notebooks.json` as shown above

### Option C: Use the `/notebooklm` Prompt (Easiest)

1. Open your NotebookLM notebook (new or existing)
2. Copy the full notebook URL
3. In Claude Code, just say:
   ```
   Add this NotebookLM to my library: https://notebooklm.google.com/notebook/YOUR_NOTEBOOK_ID
   ```
   The NotebookLM skill will detect the link, extract the ID, and register it.

### Verify Notebook Registration

```bash
python3 ~/.claude/skills/notebooklm/scripts/run.py list_notebooks
```

You should see `lmbrain` in the output.

---

## Troubleshooting

| Symptom | Solution |
|---------|----------|
| `/lmbrain recall` returns empty | Run `/lmbrain wrap` first to record session memory |
| Script not found | Install NotebookLM skill — see [github.com/PleasPrompto/notebooklm-skill](https://github.com/PleasPrompto/notebooklm-skill) |
| Auth expired | Run `/notebooklm` and re-authenticate |
| Plugin not showing | Check `enabledPlugins` and `extraKnownMarketplaces` in settings.json |
| Browser state stale | Run `/notebooklm` to refresh authentication |
| Browser not found | Run `python -m patchright install chrome` in the notebooklm venv |
| ModuleNotFoundError | Ensure virtual environment is activated: `source ~/.claude/skills/notebooklm/.venv/bin/activate` |

---

## Testing

A test script (`test_install.sh` at the repo root) validates the install script in a fresh container:

```bash
docker run -it --rm \
  -v $(pwd):/lm-brain \
  ubuntu:24.04 \
  bash /lm-brain/test_install.sh
```

This spins up a clean Ubuntu container, installs dependencies, and runs 12 validation checks covering:
- All plugin files present
- `upload_source.py` in the right location
- `settings.json` created and correctly configured
- `enabledPlugins` entry present

Full end-to-end testing (plugin reload, `/lmbrain recall`) requires a real Claude Code session with OAuth — not possible in a headless container.

---

## Uninstall

To remove the plugin:

1. Delete the plugin directory: `rm -rf ~/.claude/plugins/lmbrain`
2. Remove from `extraKnownMarketplaces` in settings.json
3. Remove from `enabledPlugins` in settings.json
4. Reload plugins
