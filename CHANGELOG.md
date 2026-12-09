# Changelog

## 0.1.0 (unreleased)

- The `tracepanel` plugin and marketplace for Claude Code: `/tracepanel:verify`,
  `/tracepanel:why-slow`, `/tracepanel:report`. The MCP server comes from the
  project's `mcp install`, not the plugin.
- Skills: `tracepanel-setup` (per stack), `tracepanel-loop`, `perf-budgets`.
- `tracepanel-workspace` skill: Tracepanel in several repositories at once,
  one shared agent and store (or one per repo), Docker apps on a host agent.
- Works with the 0.17 SDKs: setup writes the MCP config by hand when there is
  no `mcp install`; the loop and commands fall back to curl, `wait_for_trace`
  and `compare_traces`.
- Java 0.16 connects the agent of its version by hand; Docker setups pass
  the agent's token; the loop ends with `annotate`.
