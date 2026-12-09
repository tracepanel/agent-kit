---
name: tracepanel-loop
description: Verifies a code change at runtime with Tracepanel and shows the user what it did. Saves a baseline, requests the changed endpoints, checks them (PASS or FAIL against budgets, the baseline, errors and new issues) and writes a before/after report with SQL, time, issues, console links and snapshot files. Use after changing code that a request, task or command runs (views, handlers, queries, serializers, ORM models, templates, middleware, tasks), before saying the work is done, and when the user asks what a change did, why an endpoint is slow, or for a report for a PR.
---

# Verify a change at runtime, then show it

Reading the code tells what should happen; the trace tells what did. Run this
loop for every change to code a request, task or command runs, and finish
with a report the user can read. The tools are the `tracepanel` MCP server's,
set up in the project's config by `mcp install`. If they are missing, use the
`tracepanel-setup` skill (or the SDK's `mcp install` when Tracepanel is
already in the app), then ask the user to reload the MCP servers (`/mcp` in
Claude Code) and continue once the tools are there. If they answer that
there is no store, the app hasn't recorded a trace yet: start it and make a
request. With an SDK before 0.18 the tools only read: see
[Before 0.18](#before-018).

## The loop

1. **Before the change: record "before".**
   - `find_traces` with `route:/the/path` (or `kind:task task:shop.tasks.*`) for a
     recent trace of each endpoint you'll touch. None? `request` the path
     once. Note each trace's id: it is the "before" of the report.
   - `baseline_save` with a query for those endpoints, such as
     `route:/api/orders*`. `check` then fails what got slower or ran more SQL
     than before, not only what breaks a budget.
2. **Make the change.** The app's autoreload picks it up; if the server
   doesn't reload (production-mode servers, compiled languages), restart the
   process you started.
3. **Request what changed.**
   - `request` with the path (GET or HEAD) returns the status, time, body and
     the trace it left. Request every endpoint the change touches, including
     ones it could slow down indirectly (a shared serializer, a model method).
   - For POST, PUT, PATCH, DELETE or OPTIONS use `request_write`: it can
     change the app's data, so the client asks the user first. Say which
     request and why before calling it. Prefer a test or a seeded dev database for writes.
   - Tasks: request the endpoint that enqueues the task, then
     `wait_for_trace` with `kind:task task:<its name>`. Tests: run them with
     Tracepanel on (such as `pytest --tracepanel`), then `find_traces` with
     the test's name.
   - Auth: pass `headers`, such as `{"Authorization": "Bearer …"}`. If the
     app's address is unknown, make one request with curl first, or start
     the MCP server with `--app-url`.
4. **Read what it did when needed.** A status of 400 or more, an error, or an
   issue in the summary: `get_trace` (focus `issues`; `sql` for every
   statement, `tree` for the whole call tree). Issues come with the line of
   code and the fix, such as an N+1 with its `select_related()`; fix and go
   back to step 3.
5. **`check`** with the same query, or `trace` for one trace. `PASS`, or
   `FAIL` with a line per broken rule: a budget (`sql 74 > 10`), the
   baseline (`time 182 ms (baseline 31 ms, +487%)`), an error, a new issue.
   Fix what it names. If the change makes a budget wrong on purpose, say so
   and ask before raising it; never loosen `tracepanel.toml` silently.
6. **`report`** with the before and after trace ids and a title, such as
   "Fix N+1 in the product list". Show the user its Markdown as it is: the
   summary line, the before/after table, the issues fixed or new with file
   and line, the console links. It also writes `.tracepanel/reports/<date>-<slug>/`
   with `report.md` and a snapshot HTML file of each trace. Put the Markdown
   in the PR description when you open one, and name the snapshot files to
   attach.
7. **`annotate`** the trace after the change with a line on what you changed
   and why, such as `N+1 removed with select_related(), commit abc123`. The
   user sees it on the trace in the console and the panel, and on the
   console's Agent page. `report` notes its own summary there by itself.

One `check` per round, one `report` and one `annotate` at the end. When
several endpoints changed, report the one that matters most and list the
others' `check` lines.

## Profile when SQL doesn't explain the time

When `check` fails on time with no new issue and flat SQL, or the change is
CPU-heavy (loops over many items, serialization, parsing, templates):

1. `request` with `profile: cpu` (`memory` for memory as well; its time is
   slower, so compare memory-profiled traces only with each other).
2. `get_profile` on the trace: functions by self and total time, the hottest
   paths with `file:line`, time waiting on calls. `kind: memory` gives the
   peak and allocation sites.
3. Fix, request again with the same profile, `compare_traces` for the
   functions whose time changed, then `check` and `report` as above.

Outside `request`, the header `X-Tracepanel-Profile: 1` (or `memory`)
profiles any request, and goes on to the services it calls.

## Other tools

- `compare_traces(before, after)`: what changed between two traces, when a
  `report` would be too much (a quick check mid-change).
- `list_endpoints`: p50, p95 and SQL per call for every endpoint.
- `list_issues`, `get_issue`: the project's open issues by place in code.
- `list_calls`: the heaviest statements and calls to Redis, HTTP and others.
- `search_logs`: log records, by trace too (`trace:` and `has:dump`).

Searches take the console's filters: `route:/api/* status>=500`,
`has:n+1 duration>200ms`, `kind:task state:FAILURE since:1h`. A wrong filter's
error lists the known ones.

## Before 0.18

The 0.17 server has the reading tools (`find_traces`, `get_trace`,
`get_profile`, `wait_for_trace`, `compare_traces`, `list_*`, `search_logs`)
but no `request`, `request_write`, `check`, `baseline_save` or `report`. Run
the same loop with these:

1. "Before": `find_traces` for a recent trace of each endpoint; none, then
   make the request with curl (step 2) and take its trace.
2. Request with curl (`curl -s -o /dev/null -w '%{http_code}'
   http://127.0.0.1:PORT/the/path`; writes only with the user's yes, as with
   `request_write`), then `wait_for_trace` with `route:/the/path` and an
   `after` of just before the request. Profile with the header
   `X-Tracepanel-Profile: 1`.
3. `get_trace` for issues, as in step 4 of the loop.
4. In place of `check` and `report`: `compare_traces` with the before and
   after trace ids. Show the user its output as it is, then a line on the
   verdict: faster or slower, SQL up or down, issues fixed or new. Budgets
   and the baseline aren't checked; say so.

Upgrading the SDK to 0.18 brings `request`, `check` and `report`.

## Without the MCP tools

In CI or a session where the tools aren't loaded, the agent's command line
gives the same verdict: `tracepanel-agent check --query "route:/the/path"`
(exit 1 on FAIL, 2 when it can't check; 0.18 and newer). See the
`perf-budgets` skill.
