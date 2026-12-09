---
name: tracepanel-setup
description: Adds Tracepanel to a project so the coding agent can see what the app does at runtime (SQL, calls, errors, logs, timings) through the tracepanel MCP server. Detects the stack (Django, FastAPI, Flask, Starlette, Falcon, Celery and other Python task queues, Express, NestJS, Next.js, Nuxt, Vite, Angular, Bun, Go, Spring Boot, Micronaut, Ktor), installs the SDK, connects the MCP server (`mcp install`, or by hand before 0.18), starts the app and confirms traces arrive. Use when the user asks to set up, install or connect Tracepanel, or when the tracepanel tools are missing or report no traces.
---

# Set up Tracepanel

Goal: the app records traces into `.tracepanel/` in the project root, and the
coding agent reads them through the `tracepanel` MCP server. Do the steps in
order and stop at the first one that fails, saying why.

## 1. Detect the stack

Look at the project root (and the service's folder in a monorepo). Read only
the reference that matches; read two for a frontend plus a backend.

| Signs | Reference |
| --- | --- |
| `manage.py`, `django` in the dependencies | [django.md](references/django.md) |
| `celery`, `rq`/`django-rq`, `huey`, `django-q2`, `dramatiq`, `faststream` | [python-task-queues.md](references/python-task-queues.md), plus the web framework's |
| `fastapi` | [fastapi.md](references/fastapi.md) |
| `flask` | [flask.md](references/flask.md) |
| `starlette` without FastAPI | [starlette.md](references/starlette.md) |
| `falcon` | [falcon.md](references/falcon.md) |
| `sqlalchemy` (any framework) | [sqlalchemy.md](references/sqlalchemy.md), plus the framework's |
| `express` | [express.md](references/express.md) |
| `@nestjs/core` | [nestjs.md](references/nestjs.md) |
| `next` | [nextjs.md](references/nextjs.md) |
| `nuxt` | [nuxt.md](references/nuxt.md) |
| `vite` with no server framework (an SPA and a separate API) | [vite-spa.md](references/vite-spa.md) |
| `@angular/core` | [angular.md](references/angular.md) |
| `bun.lock`, `Bun.serve` | [bun.md](references/bun.md) |
| `go.mod` | [go.md](references/go.md) |
| `spring-boot` in `build.gradle(.kts)` or `pom.xml` | [spring-boot.md](references/spring-boot.md) |
| `io.micronaut` | [micronaut.md](references/micronaut.md) |
| `io.ktor` | [ktor.md](references/ktor.md) |

The package manager follows the lockfile: `uv.lock` → `uv add`,
`poetry.lock` → `poetry add`, else `pip install` into the project's virtualenv;
`pnpm-lock.yaml`, `yarn.lock`, `bun.lock`, else `npm install`.

## 2. Install and wire the SDK

Follow the reference: install the package, add the lines it shows, keep the
project's style. Tracepanel is a development tool: it turns on in debug or
development mode (or under `tracepanel run`, or with `TRACEPANEL_ENABLED=1`)
and does nothing otherwise, so don't guard it further. Add `.tracepanel/` to
`.gitignore`.

## 3. Connect the MCP server

Run the SDK's install command in the project root, with stdin closed
(`< /dev/null`). It writes the server into the configs of the coding agents
the project uses (`.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json`,
`.codex/config.toml`) with the right command for this project, and a short
block of instructions into `AGENTS.md` (and `CLAUDE.md` when there is one).
Running it again changes nothing.

| SDK | Command |
| --- | --- |
| Python with uv | `uv run tracepanel mcp install` |
| Python without uv | `tracepanel mcp install` from the project's virtualenv, as `.venv/bin/tracepanel mcp install` |
| JavaScript | `npx @tracepanel/js mcp install` |
| Go | `go run github.com/tracepanel/tracepanel-go/cmd/tracepanel mcp install` (the version in `go.mod`) |
| Java, Kotlin | No `mcp install` yet: see below |
| Anything else (OpenTelemetry only) | `tracepanel-agent mcp install` (the agent on `PATH`, as from `npm install -g @tracepanel/agent@0.18`) |

`--client claude,cursor,vscode,codex` (or `all`) names the clients when the
project has none of their files yet. Show the user the lines it printed.

Java and Kotlin: the Java SDK is at 0.16 until its next release, and the
agent of 0.16 has no `mcp install`, no `request`, `check`, `report` or
`annotate`, only the tools that read traces. Connect the agent of the SDK's
version by hand:

```bash
claude mcp add --scope project tracepanel -- npx -y @tracepanel/agent@0.16.0 mcp
```

For the other clients, write the same command (`npx`, args `["-y",
"@tracepanel/agent@0.16.0", "mcp"]`) as
[mcp-by-hand.md](references/mcp-by-hand.md) shows. Tell the user that
`mcp install` and the tools that verify a change come to Java with its next
release.

`mcp install` came with 0.18. An older SDK answers
`tracepanel-agent: unknown option install` (Python, the agent) or
`tracepanel-agent mcp: connection closed: initialize request` (JavaScript and
Go, which start the server instead). Then write the configs and the
instructions by hand as [mcp-by-hand.md](references/mcp-by-hand.md) shows,
and tell the user that the SDK's 0.18 does it for them, with more tools.

The project's config is the one place the server is set up: only the SDK
knows the command that runs it. A coding agent loads a new server when it
reloads its MCP servers. If the `tracepanel` tools aren't in this session
yet, finish the steps below with the command line, then ask the user to
reload: in Claude Code, `/mcp` (approve the `tracepanel` server, or restart
the session); Codex reads `.codex/config.toml` only in a trusted project.

## 4. Start the app and confirm traces

1. Start the app as the reference says, in the background, on a port that is
   free. Leave a server the user already runs alone: use it instead.
2. Make one request to a real endpoint (`curl -s -o /dev/null -w '%{http_code}'
   http://127.0.0.1:PORT/...`). The first request starts the Tracepanel agent,
   which creates `.tracepanel/`.
3. Confirm the trace:
   - with the MCP tools: `find_traces` lists the request (`route:/the/path`);
     `request` with the path (0.18) makes the request and returns the trace
     it left (it doesn't check it: `check` does);
   - without them: `tracepanel-agent check --query "route:/the/path"` (0.18;
     the same agent command the SDK runs, such as `uv run tracepanel-agent
     check` or `npx --package @tracepanel/agent tracepanel-agent check`)
     prints a line for the endpoint. On a fresh store it may print `FAIL`
     and exit 1, for an issue the app already has: the trace arrived all the
     same. Only `No traces` (exit 2) means none arrived. Before 0.18, a
     `Tracepanel-Id` header in the response (`curl -s -D - -o /dev/null
     URL`) says the request was traced.
4. No trace: check that Tracepanel is on (debug mode or `TRACEPANEL_ENABLED=1`),
   that the process you started is the one that answered, and the app's log
   for a line from Tracepanel. Fix, restart, try again.

Stop the processes you started unless the user wants them running.

## 5. Tell the user

Say in a few lines: what you installed and changed (files), how to start the
app, where the console is (the reference says; any traced response's
`Tracepanel-Url` header has the trace's link), and whether a restart of the coding agent is needed for the MCP tools.
Then the `tracepanel-loop` skill verifies each change.
