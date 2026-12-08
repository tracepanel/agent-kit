---
description: Find out why an endpoint is slow from its Tracepanel traces and profile - SQL, calls, issues, hot code
argument-hint: "<endpoint, e.g. GET /api/orders or /api/orders?page=2>"
disable-model-invocation: true
---

Find out why this endpoint is slow, from its runtime behaviour: $ARGUMENTS

Use the `tracepanel` MCP tools; don't guess from the code alone.

Before anything else: this needs the `tracepanel` MCP tools. If they aren't
available, run the `tracepanel-setup` skill (or just the SDK's
`mcp install` when Tracepanel is already in the app), ask the user to reload
the MCP servers with `/mcp`, and stop until they are there. With an SDK
before 0.18 there is no `request`, `check` or `report` tool: request with
curl, take the trace with `wait_for_trace`, and in place of `check` and
`report` show the user `compare_traces` of before and after as it is (the
`tracepanel-loop` skill's "Before 0.18").

1. `request` the endpoint (a path from the argument; a method other than GET
   or HEAD needs `request_write`, which asks the user first). Note the
   trace id, the time and the SQL count.
2. `get_trace` on it (focus `issues`). Where the time goes: issues with
   their line of code (N+1, duplicates, slow queries), the SQL time against
   the whole, calls to other services and their traces, waiting.
3. When SQL and calls don't explain the time, `request` again with
   `profile: cpu` and read `get_profile`: the hottest functions and paths
   with `file:line`. `list_endpoints` puts the time next to the endpoint's
   p50 and p95.
4. Answer in a few lines: the time and where it goes (in ms and shares),
   the cause with its file and line, and the fix you propose. Ask before
   changing code. Once fixed, the `tracepanel-loop` skill verifies it and
   writes the report.

No argument: `list_endpoints` and take the slowest by p95 that has traffic,
saying which one you picked.
