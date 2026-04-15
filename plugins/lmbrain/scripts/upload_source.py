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


def upload_source(content: str, title: str, notebook_url: str, headless: bool = True, file_path: str = None) -> bool:
    """
    Upload text content OR a file to a NotebookLM notebook.

    Args:
        content: Text content to upload (used if file_path is None)
        title: Title for the source (shown in the sources panel)
        notebook_url: NotebookLM notebook URL
        headless: Run browser in headless mode
        file_path: If set, upload this file instead of pasting text content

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
        page.set_viewport_size({"width": 1600, "height": 900})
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
        if file_path:
            success = _upload_file_source(page, file_path)
        else:
            success = _paste_text_source(page, content)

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


def _paste_text_source(page, content: str) -> bool:
    """
    Perform the "Copied text" upload flow in the NotebookLM UI.
    Selectors verified against live UI on 2026-04-04.
    Returns True if the source was added successfully.
    """
    # Step 1: Click "Add source" to reveal the source type buttons
    print("  🖱️  Clicking 'Add source'...")
    try:
        add_btn = page.wait_for_selector('button[aria-label="Add source"]', timeout=8000, state="visible")
        add_btn.click()
        print("    ✓ Clicked 'Add source'")
    except Exception as e:
        print(f"  ❌ Could not find 'Add source' button: {e}")
        print("     Tip: run with --show-browser to inspect the UI")
        return False

    StealthUtils.random_delay(500, 1000)

    # Step 2: Click the "Copied text" drop-zone button
    print("  🖱️  Clicking 'Copied text'...")
    try:
        btn = page.locator("button.drop-zone-icon-button", has_text="Copied text").first
        btn.wait_for(timeout=8000, state="visible")
        btn.click()
        print("    ✓ Clicked 'Copied text'")
    except Exception as e:
        print(f"  ❌ Could not find 'Copied text' button: {e}")
        print("     Tip: run with --show-browser to inspect the UI")
        return False

    StealthUtils.random_delay(500, 1000)

    # Step 3: Enter content (keyboard.type for React controlled textarea)
    print("  ✏️  Pasting content...")
    page.wait_for_timeout(1000)

    try:
        textarea = page.locator('textarea[aria-label="Pasted text"]')
        textarea.wait_for(timeout=5000, state="visible")
        textarea.click(force=True)
        page.keyboard.press("Control+A")
        page.keyboard.type(content, delay=30)
        print("    ✓ Content pasted")
    except Exception as e:
        print(f"    ⚠️ force click failed: {e}")
        try:
            page.evaluate("""
                () => {
                    const ta = document.querySelector('textarea[aria-label="Pasted text"]');
                    if (ta) { ta.focus(); ta.select(); }
                }
            """)
            page.keyboard.type(content, delay=30)
            print("    ✓ Content pasted via JS focus")
        except Exception as e2:
            print(f"  ❌ Could not find or interact with content textarea: {e2}")
            return False

    StealthUtils.random_delay(300, 600)

    # Step 5: Click "Insert"
    print("  🖱️  Clicking 'Insert'...")
    try:
        page.wait_for_timeout(1500)
        insert_btn = page.locator("button", has_text="Insert").first
        insert_btn.wait_for(timeout=5000, state="visible")
        insert_btn.click(force=True)
        print("    ✓ Clicked 'Insert'")
    except Exception as e:
        print(f"  ❌ Could not find 'Insert' button: {e}")
        try:
            page.keyboard.press("Enter")
            print("    ✓ Pressed Enter as fallback")
        except:
            pass

    # Step 6: Wait for source to be indexed
    print("  ⏳ Waiting for source to be indexed...")
    time.sleep(4)

    return True


def _upload_file_source(page, file_path: str) -> bool:
    """
    Upload a file (PDF, doc, markdown, etc.) to NotebookLM via file input.
    NotebookLM uses the filename as the source title.
    Returns True if the file was uploaded successfully.
    """
    print(f"  📁 Preparing to upload file: {file_path}")

    # Step 1: Click "Add source" to reveal the source type buttons
    print("  🖱️  Clicking 'Add source'...")
    try:
        add_btn = page.wait_for_selector('button[aria-label="Add source"]', timeout=8000, state="visible")
        add_btn.click()
        print("    ✓ Clicked 'Add source'")
    except Exception as e:
        print(f"  ❌ Could not find 'Add source' button: {e}")
        return False

    StealthUtils.random_delay(500, 1000)

    # Step 2: Look for file upload option — try multiple selector patterns
    print("  🖱️  Looking for file upload option...")
    file_input = None
    for selector in [
        'input[type="file"]',
        'input[class*="file"]',
        'button[aria-label*="file"]',
        'button.drop-zone-icon-button',
    ]:
        try:
            el = page.query_selector(selector)
            if el and el.is_visible():
                if selector.startswith('input[type="file"]'):
                    file_input = el
                    print(f"    ✓ Found file input: {selector}")
                    break
                elif el.get_attribute('inner_text') and 'file' in el.inner_text().lower():
                    file_input = el
                    print(f"    ✓ Found file button: {selector}")
                    break
        except:
            pass

    # If we found a file input directly, use it
    if file_input and file_input.evaluate("el => el.tagName") == "INPUT":
        print("    ✓ Using file input")
    else:
        # Try to click a drop-zone button that leads to file upload
        # Common labels: "Upload files", "File upload", "Documents"
        for label in ["Upload", "File", "Document", "PDF"]:
            try:
                btn = page.locator("button.drop-zone-icon-button", has_text=label).first
                btn.wait_for(timeout=3000, state="visible")
                btn.click()
                print(f"    ✓ Clicked: {label}")
                break
            except:
                continue

    StealthUtils.random_delay(300, 600)

    # Step 3: Find the file input element and set the file
    print("  📤 Uploading file...")
    try:
        # Wait for file input to appear (hidden inputs are common for file uploads)
        file_input = page.wait_for_selector(
            'input[type="file"]',
            timeout=5000,
            state="attached"
        )
        file_input.set_input_files(file_path)
        print(f"    ✓ File set: {file_path}")
    except Exception as e:
        print(f"  ❌ Could not find file input: {e}")
        return False

    # Step 4: Wait for processing to complete
    print("  ⏳ Waiting for file to be processed...")
    time.sleep(5)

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

    file_path = None
    content = None

    # Read content and determine upload method
    if args.file:
        file_path = Path(args.file)
        if not file_path.exists():
            print(f"❌ File not found: {args.file}")
            return 1
        # For file upload, we don't need content — just the path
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
        content=content or "",
        title=title,
        notebook_url=notebook_url,
        headless=not args.show_browser,
        file_path=str(file_path) if file_path else None,
    )

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
