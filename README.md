# Tracepanel agent kit

A Claude Code plugin and [Agent Skills](https://agentskills.io) that let a
coding agent check what its change does at runtime, and show you.

[Tracepanel](https://tracepanel.dev) records each request, task and command
your app runs in development: its SQL, calls, errors, logs and timings, and
the issues in them (N+1 and duplicate queries, slow queries, exceptions) with
their place in the code. Its MCP server gives a coding agent these traces.
This kit teaches the agent to use them as a habit: after each change, request
what changed, check it against the baseline and your budgets, and hand you a
before/after report with SQL, time, issues, console links and snapshot files
for the pull request.

```text
## Fix N+1 in the product list

GET /api/catalog/products: 74 → 2 SQL, 17 ms → 8 ms, 3 N+1 fixed
```

## What's inside

| Part | What it does |
| --- | --- |
| `tracepanel-setup` skill | Detects the stack, installs the SDK, connects the MCP server (`mcp install`), starts the app and confirms traces arrive. A reference per stack: Django (DRF, Ninja, HTMX, GraphQL, Channels, SPA, SQL Server), Celery, RQ, Huey, django-q2, Dramatiq, FastStream, FastAPI, Flask, Starlette, Falcon, SQLAlchemy, Express, NestJS, Next.js, Nuxt, Vite, Angular, Bun, Go (net/http, gin, Echo, pgx, GORM, go-redis), Spring Boot (Java, Kotlin), Micronaut, Ktor. |
| `tracepanel-loop` skill | The loop for any change: `baseline_save`, change, `request`, `check` (PASS or FAIL with a line per rule), `report` shown to you. When to profile, when a request that writes needs your yes. |
| `perf-budgets` skill | Writes `[budgets]` in `tracepanel.toml` from what the app does today and adds `tracepanel-agent check` to CI, with GitHub Actions annotations. |
| `/tracepanel:verify [focus]` | Verifies the change in the working tree: the endpoints it touches, requested, checked and reported. |
| `/tracepanel:why-slow <endpoint>` | Where an endpoint's time goes: SQL, calls, issues, a CPU profile when needed. |
| `/tracepanel:report [title]` | The before/after report of the change, for the PR or the chat. |
| MCP server | `tracepanel-agent mcp`, the server of Tracepanel's agent, when the agent is on `PATH`. |

The kit needs Tracepanel 0.18 or newer: `mcp install`, `request`, `check`,
`baseline_save` and `report` came with it.

## Install in Claude Code

```text
/plugin marketplace add tracepanel/agent-kit
/plugin install tracepanel@tracepanel
```

From a shell, the same is
`claude plugin marketplace add tracepanel/agent-kit` and
`claude plugin install tracepanel@tracepanel`. Then ask in your project:
"Set up Tracepanel in this project". The `tracepanel-setup` skill does the
rest.

To give the whole team the plugin, commit it in the project's
`.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "tracepanel": {
      "source": { "source": "github", "repo": "tracepanel/agent-kit" }
    }
  },
  "enabledPlugins": { "tracepanel@tracepanel": true }
}
```

### The MCP server and your SDK

The plugin starts `tracepanel-agent mcp` from the project's directory. That
works when the `tracepanel-agent` program is on `PATH`: an activated
virtualenv with the `tracepanel` package, or `npm install -g
@tracepanel/agent`. The SDKs keep the agent off `PATH` otherwise (in
`node_modules`, a uv environment or a download cache), so set the server up
in the project with your SDK's command instead. The `tracepanel-setup` skill
runs it for you:

| SDK | Command |
| --- | --- |
| Python with uv | `uv run tracepanel mcp install` |
| Python with pip | `tracepanel mcp install`, from the project's virtualenv |
| JavaScript | `npx @tracepanel/js mcp install` |
| Go | `go run github.com/tracepanel/tracepanel-go/cmd/tracepanel mcp install` |
| Java, Kotlin | `tracepanel-agent mcp install` |

It writes the server into `.mcp.json` (and `.cursor/mcp.json`,
`.vscode/mcp.json`, `.codex/config.toml` for the clients the project uses),
with the command that runs the SDK's agent on the project's store, and a short
block on the loop into `AGENTS.md`. Commit them, and the team's coding agents
get the server with or without the plugin.

Claude Code connects once when the project's server and the plugin's run the
same command and arguments. When they differ (an SDK's command, or a
`--dir`), the session has both, reading the same store: turn the plugin's off
in `/mcp`, or leave it. When `tracepanel-agent` isn't on `PATH`, the plugin's
server shows as failed in `/mcp` and the project's answers.

## Use the skills in other agents

The skills follow the [Agent Skills](https://agentskills.io/specification)
format, which Codex, Cursor, GitHub Copilot, Gemini CLI, OpenCode and others
read. The slash commands and the bundled MCP config are Claude Code's; other
agents get the MCP server from `mcp install` (above) and the same loop from
the skills.

Install the skills with the [`skills`](https://github.com/vercel-labs/skills)
command line, which knows where each agent looks:

```bash
npx skills add tracepanel/agent-kit                 # pick the skills and agents
npx skills add tracepanel/agent-kit -a codex        # Codex: .agents/skills/
```

Or copy them by hand: `skills/<name>/` into `.agents/skills/` for Codex (in
the project, or `~/.agents/skills/` for all projects), `.claude/skills/` for
Claude Code without the plugin, or the folder your agent documents. In Codex,
`/skills` lists them and `$tracepanel-loop` calls one by name; Codex also
picks them by their description.

## Develop

```bash
claude plugin validate .            # the plugin and the marketplace
python3 scripts/validate.py         # the skills' frontmatter and links, the commands, the wording
npx markdownlint-cli2               # Markdown style
claude --plugin-dir .               # try the plugin from this checkout
```

## License

MIT. See [LICENSE](LICENSE).
