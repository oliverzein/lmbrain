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
import re
import sys
import time
import traceback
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

        # Wait for final URL to settle — catches JS-based auth redirects
        try:
            page.wait_for_url(re.compile(r"^https://notebooklm\.google\.com/"), timeout=10000)
        except Exception:
            if "accounts.google.com" in page.url:
                print("  ❌ Redirected to Google login — re-authenticate first:")
                print("     python scripts/run.py auth_manager.py reauth")
            else:
                print("  ❌ Notebook URL did not resolve in time")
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
        # Fallback: look for any button containing "Add source" text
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
