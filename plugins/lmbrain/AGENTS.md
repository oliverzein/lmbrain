# LMBrain Plugin

This plugin provides automatic session wrapping to LMBrain (NotebookLM).

## Skills
- `/wrap-session` - Manually synthesize and upload the current session
- `/recall-session` - Retrieve project context from LMBrain

## Hooks
- PreCompact hook automatically runs `/wrap-session` before context compaction

Do not edit manually.
