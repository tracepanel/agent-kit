# The MCP server on the shared store

The MCP server reads one store, the one it is started on. In the shared mode
each repo's server must name the workspace's store, or it reads the repo's
own, empty `.tracepanel/`. The coding agent starts the server in the folder
it runs in (the repo's root, or the workspace's), so a relative path is
relative to that folder.

## In each repo

With Tracepanel 0.18 or newer, run the SDK's install command in the repo's
root, as step 3 of [tracepanel-setup](../../tracepanel-setup/SKILL.md) says,
with `--dir` and the store's path from that root:

```bash
uv run tracepanel mcp install --dir ../.tracepanel                                    # Python with uv
npx @tracepanel/js mcp install --dir ../.tracepanel                                   # JavaScript
go run github.com/tracepanel/tracepanel-go/cmd/tracepanel mcp install --dir ../.tracepanel  # Go
```

Java and Kotlin: the Java SDK is at 0.16 until its next release, and the
agent of 0.16 has no `mcp install`. On the shared store, which the agent of
0.18 serves (see [shared-store.md](shared-store.md)), connect the agent of
0.18 by hand: `claude mcp add --scope project tracepanel -- npx -y
@tracepanel/agent@0.18.0 mcp --dir ../.tracepanel`. A Java repo with a store
of its own gets the agent of its version instead: `claude mcp add --scope
project tracepanel -- npx -y @tracepanel/agent@0.16.0 mcp`, with the tools
that read traces only.

It writes the server with `--dir ../.tracepanel` after the SDK's `mcp`
command, into the configs of the coding agents the repo uses, and the block
on the tools into `AGENTS.md`. A Python repo whose `[tool.tracepanel]` names
the store needs no `--dir`: `tracepanel mcp` reads it there.

Before 0.18 there is no `mcp install` (Python's prints
`unknown option install`, JavaScript's and Go's start the server and wait on
stdin, so run it with `< /dev/null`). Write the config by hand. Before 0.18
the JavaScript and Go commands take no `--dir`, so give the store in the
server's environment; it works with every version:

```json
{
  "mcpServers": {
    "tracepanel": {
      "type": "stdio",
      "command": "npx",
      "args": ["@tracepanel/js", "mcp"],
      "env": { "TRACEPANEL_DIR": "../.tracepanel" }
    }
  }
}
```

| SDK | `command` | `args` | The store |
| --- | --- | --- | --- |
| Python with uv | `uv` | `["run", "tracepanel", "mcp"]` | `[tool.tracepanel] dir`, or `env` `TRACEPANEL_DIR` |
| Python without uv | `.venv/bin/tracepanel` | `["mcp"]` | the same |
| JavaScript | `npx` | `["@tracepanel/js", "mcp"]` | `env` `TRACEPANEL_DIR` |
| Go | `go` | `["run", "github.com/tracepanel/tracepanel-go/cmd/tracepanel", "mcp"]` | `env` `TRACEPANEL_DIR` |
| Java, Kotlin | `npx` | `["-y", "@tracepanel/agent@0.18.0", "mcp", "--dir", "../.tracepanel"]` | `--dir` |

That is `.mcp.json` for Claude Code. Cursor's `.cursor/mcp.json` has the same
shape; VS Code's `.vscode/mcp.json` names the key `servers`; Codex's
`.codex/config.toml` is `[mcp_servers.tracepanel]` with `command`, `args` and
`env = { TRACEPANEL_DIR = "../.tracepanel" }`. Keep the other servers in the
file.

## In the workspace root

When the user runs the coding agent from the workspace, it needs a server
there too, on `.tracepanel`. The workspace has no SDK of its own: run the
agent's `mcp` command at the version the repos use, from npm:

```json
{
  "mcpServers": {
    "tracepanel": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@tracepanel/agent@0.18.0", "mcp", "--dir", ".tracepanel"]
    }
  }
}
```

With 0.18 or newer, `mcp install` writes it and the `AGENTS.md` block:
`npx -y @tracepanel/agent@0.18.0 mcp install --dir .tracepanel --command "npx -y @tracepanel/agent@0.18.0 mcp"`.
`tracepanel-agent mcp --dir .tracepanel`, with the agent on `PATH`, works as
well. Pin the version: an agent of another minor may read another store
format and find nothing. The one exception is Java, still at 0.16: its
services share the store of the 0.18 agent, so the server there is 0.18 too.

## Check

`<command> < /dev/null` from the folder the config is in starts the server
and exits at once with `tracepanel-agent mcp: connection closed: initialize
request`; an error about a missing program means the command is wrong. Once
the coding agent has reloaded its MCP servers (`/mcp` in Claude Code, and
approve `tracepanel`), `find_traces` lists the traces of every service.
