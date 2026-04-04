# LMBrain Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Claude Code skill with `/wrap-session` and `/recall-session` commands that store and retrieve project knowledge in a Google NotebookLM notebook (LMBrain).

**Architecture:** A thin skill that delegates all browser/auth work to the existing `notebooklm` skill (`~/.claude/skills/notebooklm/`). The only new code is `upload_source.py` (browser automation for uploading text to NotebookLM) and `SKILL.md` (Claude instructions). An `install.sh` deploys both to the right locations.

**Tech Stack:** Python 3, Patchright (Playwright fork), existing `notebooklm` skill infrastructure (BrowserFactory, StealthUtils, NotebookLibrary, AuthManager)

---

## File Map

| File | Action | Purpose |
|---|---|---|
| `SKILL.md` | Create | Skill definition: triggers, `/wrap-session` and `/recall-session` workflows |
| `scripts/upload_source.py` | Create | Browser automation: uploads text as a new source to NotebookLM |
| `install.sh` | Create | Deploys SKILL.md → `~/.claude/skills/lmbrain/`, copies upload_source.py → `~/.claude/skills/notebooklm/scripts/` |

---

## Task 1: Create install.sh

**Files:**
- Create: `install.sh`

- [ ] **Step 1: Write install.sh**

```bash
#!/usr/bin/env bash
set -e

NOTEBOOKLM_SCRIPTS="$HOME/.claude/skills/notebooklm/scripts"
SKILL_DEST="$HOME/.claude/skills/lmbrain"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🔧 Installing LMBrain skill..."

# Check notebooklm skill exists
if [ ! -d "$NOTEBOOKLM_SCRIPTS" ]; then
  echo "❌ notebooklm skill not found at $NOTEBOOKLM_SCRIPTS"
  echo "   Install it first: https://github.com/anthropics/claude-code"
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
```

- [ ] **Step 2: Make it executable**

```bash
chmod +x install.sh
```

- [ ] **Step 3: Commit**

```bash
git init  # if not already a git repo
git add install.sh
git commit -m "feat: add install.sh"
```

---

## Task 2: Create upload_source.py — argument parsing and entry point

The script follows the exact same pattern as `ask_question.py` in the notebooklm skill.

**Files:**
- Create: `scripts/upload_source.py`

- [ ] **Step 1: Write the script skeleton**

```python
#!/usr/bin/env python3
"""
Upload a text source to a NotebookLM notebook.

Navigates to the notebook, clicks "Add source" → "Paste text",
enters the provided content, and confirms the upload.

Usage:
    python scripts/run.py upload_source.py --file /tmp/summary.md --notebook-id lmbrain
    python scripts/run.py upload_source.py --text "content here" --notebook-id lmbrain
"""

import argparse
import sys
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))

from auth_manager import AuthManager
from notebook_manager import NotebookLibrary
from browser_utils import BrowserFactory, StealthUtils


def upload_source(content: str, title: str, notebook_url: str, headless: bool = True) -> bool:
    """
    Upload text content as a new source to a NotebookLM notebook.

    Args:
        content: Text content to upload
        title: Title for the source (shown in the sources panel)
        notebook_url: NotebookLM notebook URL
        headless: Run browser in headless mode

    Returns:
        True if upload succeeded, False otherwise
    """
    auth = AuthManager()

    if not auth.is_authenticated():
        print("⚠️  Not authenticated. Run: python auth_manager.py setup")
        return False

    print(f"📤 Uploading source: {title}")
    print(f"📚 Notebook: {notebook_url}")

    playwright = None
    context = None

    try:
        playwright = sync_playwright().start()
        context = BrowserFactory.launch_persistent_context(playwright, headless=headless)

        page = context.new_page()
        print("  🌐 Opening notebook...")
        page.goto(notebook_url, wait_until="domcontentloaded")

        # Verify we landed on NotebookLM (not Google login)
        if "accounts.google.com" in page.url:
            print("  ❌ Redirected to Google login — re-authenticate first:")
            print("     python scripts/run.py auth_manager.py reauth")
            return False

        # Wait for notebook to fully load (chat input is a good proxy)
        print("  ⏳ Waiting for notebook to load...")
        try:
            page.wait_for_selector("textarea.query-box-input", timeout=15000, state="visible")
        except Exception:
            try:
                page.wait_for_selector('textarea[aria-label="Feld für Anfragen"]', timeout=5000, state="visible")
            except Exception:
                print("  ❌ Notebook did not load in time")
                return False

        # --- Upload flow ---
        success = _paste_text_source(page, title, content)

        if success:
            print(f"  ✅ Source '{title}' uploaded successfully!")
        else:
            print(f"  ❌ Failed to upload source '{title}'")

        return success

    except Exception as e:
        print(f"  ❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        if context:
            try:
                context.close()
            except Exception:
                pass
        if playwright:
            try:
                playwright.stop()
            except Exception:
                pass


def _paste_text_source(page, title: str, content: str) -> bool:
    """
    Perform the "Add source → Paste text" flow in the NotebookLM UI.
    Returns True if the source was added successfully.
    """
    # Step 1: Click "Add source" button
    print("  🖱️  Clicking 'Add source'...")
    add_source_selectors = [
        'button[aria-label="Add source"]',
        'button[aria-label="Quelle hinzufügen"]',   # German
        'button.add-source-button',
        '[data-testid="add-source-button"]',
    ]
    clicked = False
    for selector in add_source_selectors:
        try:
            btn = page.wait_for_selector(selector, timeout=5000, state="visible")
            if btn:
                btn.click()
                clicked = True
                print(f"    ✓ Found button: {selector}")
                break
        except Exception:
            continue

    if not clicked:
        # Fallback: look for any button containing "Add source" or "+" text
        try:
            btn = page.locator('button', has_text="Add source").first
            btn.wait_for(timeout=3000, state="visible")
            btn.click()
            clicked = True
            print("    ✓ Found button by text: 'Add source'")
        except Exception:
            pass

    if not clicked:
        print("  ❌ Could not find 'Add source' button")
        print("     Tip: run with --show-browser to inspect the UI")
        return False

    StealthUtils.random_delay(500, 1000)

    # Step 2: Click "Paste text" option in the menu/dialog
    print("  🖱️  Clicking 'Paste text'...")
    paste_text_selectors = [
        'button[aria-label="Paste text"]',
        'button[aria-label="Text einfügen"]',        # German
        '[data-testid="paste-text-option"]',
        'mat-option[value="paste"]',
    ]
    clicked_paste = False
    for selector in paste_text_selectors:
        try:
            opt = page.wait_for_selector(selector, timeout=5000, state="visible")
            if opt:
                opt.click()
                clicked_paste = True
                print(f"    ✓ Found option: {selector}")
                break
        except Exception:
            continue

    if not clicked_paste:
        try:
            opt = page.locator('button, mat-option, [role="menuitem"]', has_text="Paste text").first
            opt.wait_for(timeout=3000, state="visible")
            opt.click()
            clicked_paste = True
            print("    ✓ Found option by text: 'Paste text'")
        except Exception:
            pass

    if not clicked_paste:
        print("  ❌ Could not find 'Paste text' option")
        print("     Tip: run with --show-browser to inspect the UI after clicking 'Add source'")
        return False

    StealthUtils.random_delay(500, 1000)

    # Step 3: Enter title
    print("  ✏️  Entering title...")
    title_selectors = [
        'input[aria-label="Source title"]',
        'input[aria-label="Titel der Quelle"]',     # German
        'input[placeholder*="title" i]',
        'input[placeholder*="Titel" i]',
        'input[name="title"]',
        'mat-dialog-container input',
    ]
    title_entered = False
    for selector in title_selectors:
        try:
            field = page.wait_for_selector(selector, timeout=5000, state="visible")
            if field:
                field.click()
                field.fill(title)
                title_entered = True
                print(f"    ✓ Entered title in: {selector}")
                break
        except Exception:
            continue

    if not title_entered:
        print("  ⚠️  Could not find title field — proceeding without title")

    # Step 4: Enter content in the text area
    print("  ✏️  Pasting content...")
    content_selectors = [
        'textarea[aria-label="Paste your text here"]',
        'textarea[aria-label="Text hier einfügen"]',  # German
        'textarea[placeholder*="paste" i]',
        'textarea[placeholder*="text" i]',
        'mat-dialog-container textarea',
    ]
    content_entered = False
    for selector in content_selectors:
        try:
            area = page.wait_for_selector(selector, timeout=5000, state="visible")
            if area:
                area.click()
                area.fill(content)
                content_entered = True
                print(f"    ✓ Pasted content into: {selector}")
                break
        except Exception:
            continue

    if not content_entered:
        print("  ❌ Could not find content text area")
        print("     Tip: run with --show-browser to inspect the paste dialog")
        return False

    StealthUtils.random_delay(300, 600)

    # Step 5: Click "Insert" / "Add" / confirm button
    print("  🖱️  Confirming upload...")
    confirm_selectors = [
        'button[aria-label="Insert"]',
        'button[aria-label="Einfügen"]',             # German
        'button[aria-label="Add"]',
        'mat-dialog-container button[type="submit"]',
        'mat-dialog-container button.primary',
    ]
    confirmed = False
    for selector in confirm_selectors:
        try:
            btn = page.wait_for_selector(selector, timeout=5000, state="visible")
            if btn and btn.is_enabled():
                btn.click()
                confirmed = True
                print(f"    ✓ Clicked confirm: {selector}")
                break
        except Exception:
            continue

    if not confirmed:
        for label in ["Insert", "Add", "Save", "Einfügen", "Hinzufügen", "Speichern"]:
            try:
                btn = page.locator('button', has_text=label).first
                btn.wait_for(timeout=2000, state="visible")
                if btn.is_enabled():
                    btn.click()
                    confirmed = True
                    print(f"    ✓ Clicked button by text: '{label}'")
                    break
            except Exception:
                continue

    if not confirmed:
        print("  ❌ Could not find confirm button")
        return False

    # Step 6: Wait for source to appear in the sources panel
    print("  ⏳ Waiting for source to be indexed...")
    time.sleep(4)

    return True


def main():
    parser = argparse.ArgumentParser(description="Upload a text source to NotebookLM")

    content_group = parser.add_mutually_exclusive_group(required=True)
    content_group.add_argument("--file", help="Path to markdown/text file to upload")
    content_group.add_argument("--text", help="Text content to upload directly")

    parser.add_argument("--title", help="Source title (defaults to filename or first line of text)")
    parser.add_argument("--notebook-url", help="NotebookLM notebook URL")
    parser.add_argument("--notebook-id", help="Notebook ID from library")
    parser.add_argument("--show-browser", action="store_true", help="Show browser (useful for debugging selectors)")

    args = parser.parse_args()

    # Read content
    if args.file:
        file_path = Path(args.file)
        if not file_path.exists():
            print(f"❌ File not found: {args.file}")
            return 1
        content = file_path.read_text(encoding="utf-8")
        default_title = file_path.stem
    else:
        content = args.text
        first_line = content.strip().splitlines()[0] if content.strip() else "Note"
        default_title = first_line.lstrip("#").strip()[:80]

    title = args.title or default_title

    # Resolve notebook URL
    notebook_url = args.notebook_url
    if not notebook_url and args.notebook_id:
        library = NotebookLibrary()
        notebook = library.get_notebook(args.notebook_id)
        if notebook:
            notebook_url = notebook["url"]
        else:
            print(f"❌ Notebook '{args.notebook_id}' not found in library")
            return 1

    if not notebook_url:
        library = NotebookLibrary()
        active = library.get_active_notebook()
        if active:
            notebook_url = active["url"]
            print(f"📚 Using active notebook: {active['name']}")
        else:
            print("❌ No notebook specified and no active notebook set.")
            print("   Use --notebook-id or: python scripts/run.py notebook_manager.py activate --id ID")
            return 1

    success = upload_source(
        content=content,
        title=title,
        notebook_url=notebook_url,
        headless=not args.show_browser,
    )

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Commit**

```bash
git add scripts/upload_source.py
git commit -m "feat: add upload_source.py for NotebookLM source upload"
```

---

## Task 3: Discover and fix selectors with show-browser

The selectors in `upload_source.py` are best-guess. This task verifies them against the live NotebookLM UI.

**Files:**
- Modify: `scripts/upload_source.py` (selector corrections only)

- [ ] **Step 1: Run a quick upload test with the browser visible**

```bash
cd ~/.claude/skills/notebooklm
python scripts/run.py upload_source.py \
  --text "Test source content. This is a selector discovery test." \
  --title "Test Upload" \
  --notebook-id lmbrain \
  --show-browser
```

Expected: Browser opens, navigates to LMBrain, attempts the add-source flow.

- [ ] **Step 2: Check what failed**

The script prints which selector succeeded or failed at each step. If a step fails, use the browser (which stays open on error due to `--show-browser`) to inspect the element in DevTools and find the correct selector.

Update the **first entry** in the relevant selector list in `_paste_text_source()` to be the working selector. For example, if the "Add source" button has `aria-label="Add"`:

```python
# In _paste_text_source(), add_source_selectors list — put the working one first:
add_source_selectors = [
    'button[aria-label="Add"]',            # ← confirmed working selector first
    'button[aria-label="Add source"]',
    'button[aria-label="Quelle hinzufügen"]',
    ...
]
```

- [ ] **Step 3: Verify the test source appears in LMBrain**

Open https://notebooklm.google.com/notebook/bbdec2de-6018-4d65-b5df-37a37f33c59d in your browser and confirm "Test Upload" appears in the sources panel on the left.

- [ ] **Step 4: Delete the test source from NotebookLM**

In the NotebookLM UI, hover over "Test Upload" → click the three-dot menu → Delete.

- [ ] **Step 5: Commit selector fixes**

```bash
git add scripts/upload_source.py
git commit -m "fix: update NotebookLM UI selectors based on live inspection"
```

---

## Task 4: Create SKILL.md

**Files:**
- Create: `SKILL.md`

- [ ] **Step 1: Write SKILL.md**

```markdown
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

The `lmbrain` notebook must be registered in the notebooklm library. If not:
```bash
python ~/.claude/skills/notebooklm/scripts/run.py notebook_manager.py list
```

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
python ~/.claude/skills/notebooklm/scripts/run.py ask_question.py \
  --question "What is the current architecture, status, next steps, and any open problems for the {project} project? Please be specific and cite the most recent session entries." \
  --notebook-id lmbrain
```

**Step 3: Present context**

Display the answer as structured project context. If the notebook returns "no sources" or an empty answer, tell the user:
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
```

- [ ] **Step 2: Commit**

```bash
git add SKILL.md
git commit -m "feat: add SKILL.md with /wrap-session and /recall-session"
```

---

## Task 5: Install and end-to-end test

**Files:**
- No code changes — this is a verification task

- [ ] **Step 1: Run install.sh**

```bash
./install.sh
```

Expected output:
```
🔧 Installing LMBrain skill...
📋 Copying upload_source.py → /home/<user>/.claude/skills/notebooklm/scripts/
📋 Deploying skill → /home/<user>/.claude/skills/lmbrain/
✅ LMBrain skill installed!
```

- [ ] **Step 2: Verify files are in place**

```bash
ls ~/.claude/skills/lmbrain/SKILL.md
ls ~/.claude/skills/notebooklm/scripts/upload_source.py
```

Both should exist.

- [ ] **Step 3: Test /wrap-session**

In a Claude Code session in the LM-Brain project directory, invoke `/wrap-session`. Confirm:
- Claude produces a structured markdown summary
- The file is saved to `/tmp/lmbrain-LM-Brain-{date}.md`
- Upload succeeds (or fails gracefully with file path preserved)
- The source appears in the LMBrain NotebookLM notebook

- [ ] **Step 4: Test /recall-session**

In a new Claude Code session in the LM-Brain directory, invoke `/recall-session`. Confirm:
- Claude queries LMBrain with the project name
- The answer references content from the stored session

- [ ] **Step 5: Final commit**

```bash
git add -A
git commit -m "chore: verify install and end-to-end flow"
```
