## Plugin Development

**Work on `plugins/lmbrain/` in this project directory only.** Edit there first. Once confirmed working, deploy to final destination `~/.claude/plugins/lmbrain/`.

## Subagent Usage

**Offload feasible tasks to subagents.** Code review, analysis, exploration, research — if it can be handled by a subagent, have it handled by a subagent.

When to use:
- Code review / quality analysis → use `superpowers:code-reviewer`
- Bug pattern analysis → use Explore subagent
- Documentation search → use Explore or web search
- Parallel independent tasks → dispatch multiple agents via `superpowers:dispatching-parallel-agents`