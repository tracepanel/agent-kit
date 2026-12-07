---
name: perf-budgets
description: Writes performance budgets for a Tracepanel project ([budgets] in tracepanel.toml - SQL per request, time, no errors, no new issues, by endpoint or task pattern) and adds `tracepanel-agent check` to CI so a pull request fails when an endpoint gets slower or runs more queries. Use when the user asks for performance budgets, query limits, a performance gate in CI, or to stop N+1 regressions from merging.
---

# Performance budgets

A budget says what a request or task may cost. The `check` MCP tool and the
`tracepanel-agent check` command hold the traces to it and answer `PASS` or
`FAIL` with a line per broken rule. Budgets live in `tracepanel.toml` in the
project root, committed with the code, so the team and CI share them.
Both came with Tracepanel 0.18: with an older SDK, upgrade it first.

## Write them

```toml
# tracepanel.toml
[budgets]
no_errors = true            # every endpoint and task; true unless set false

[budgets."GET /api/*"]
sql_max = 10
time_max_ms = 200

[budgets."GET /api/reports/*"]
time_max_ms = 1500          # the more specific pattern wins, key by key

[budgets."task shop.tasks.*"]
time_max_ms = 5000
no_new_issues = false
```

- Keys: `sql_max` (statements per trace), `time_max_ms`, `no_new_issues`
  (default true: an issue the baseline or the endpoint's previous trace
  didn't have), `no_errors` (default true).
- A pattern is a method and a path (`GET /api/*`), a path alone (`/api/*`),
  a kind and a name (`task shop.tasks.*`, `command manage.py *`; the kinds
  are `task`, `command`, `websocket`, `rpc`, `page`), or `*`. `*` matches
  anything. Where several patterns match, the more specific one's keys win.
- Python projects may write the same as `[tool.tracepanel.budgets]` in
  `pyproject.toml` instead.

Start from what the app does today, not from round numbers:

1. Make the app's main requests (or run the tests with Tracepanel on).
2. `list_endpoints`: p50, p95 and SQL per call for each endpoint.
3. Set `sql_max` a little above today's count for endpoints with a fixed
   number of queries (a list endpoint with 3 queries gets 5, not 50). Set
   `time_max_ms` with room for a slower CI machine, such as twice the p95.
4. `check` with an empty query: every endpoint passes. A `FAIL` today is a
   real problem or a wrong budget; show the user which, don't hide it.

Never raise a budget to make a change pass without telling the user.

## Check in CI

CI needs traces from the same run: run the tests with Tracepanel on (they
record a trace per test and per request the test makes), then check them.
Exit codes: 0 PASS, 1 FAIL, 2 can't check (no store, no traces, a bad
`tracepanel.toml`).

```bash
tracepanel-agent check --budgets --format github
```

- `--budgets`: hold the traces to the budgets, which must exist (without it,
  `check` also uses the baseline `baseline_save` kept, which CI doesn't have).
- `--query "route:/api/*"` or `--trace ID` narrows what is checked.
- `--format github` adds an annotation per broken rule on the line of code
  the issue points at; `text` (the default) prints the same lines.

Workflows for GitHub Actions per stack are in
[references/github-actions.md](references/github-actions.md).
