---
description: Verify the current change at runtime with Tracepanel - request the changed endpoints, check them, report before and after
argument-hint: "[endpoint or focus, e.g. GET /api/orders]"
disable-model-invocation: true
---

Verify the change in this working tree at runtime with the `tracepanel` MCP
tools, following the `tracepanel-loop` skill. Focus: $ARGUMENTS

Before anything else: this needs the `tracepanel` MCP tools. If they aren't
available, run the `tracepanel-setup` skill (or just the SDK's
`mcp install` when Tracepanel is already in the app), ask the user to reload
the MCP servers with `/mcp`, and stop until they are there. With an SDK
before 0.18 there is no `request`, `check` or `report` tool: request with
curl, take the trace with `wait_for_trace`, and in place of `check` and
`report` show the user `compare_traces` of before and after as it is (the
`tracepanel-loop` skill's "Before 0.18").

1. Find what changed: `git diff` and `git status` (and the branch's commits
   against the default branch when the tree is clean). Map the changed code
   to the endpoints, tasks or commands that run it. With a focus above, start
   there.
2. Find a "before" trace for each with `find_traces` (traces recorded before
   the change). None? Say so: the report then has no before side, and
   `check` holds the endpoint to its budgets and to no errors and no new
   issues.
3. `request` each endpoint (GET or HEAD; `request_write` for writes, which
   asks the user first: say why before calling it). Tasks: request what
   enqueues them, then `wait_for_trace` with `kind:task`.
4. `check` the endpoints. On FAIL, read the trace with `get_trace`, name the
   cause with its file and line, and ask whether to fix it before changing
   code.
5. When it passes and a before trace exists, `report` with both traces and
   show its Markdown as it is. End with the verdict in one line per
   endpoint.

If the app isn't running, start it the way the
project does (in the background, on a free port), and stop it when done.
