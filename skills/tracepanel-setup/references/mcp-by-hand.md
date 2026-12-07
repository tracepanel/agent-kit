# The MCP server by hand (before 0.18)

`mcp install` came with Tracepanel 0.18. With an older SDK, write the server
into the coding agents' configs yourself. The server is the SDK's own `mcp`
command, run from the project root, where `.tracepanel/` is.

## How 0.17 answers `mcp install`

Run the install command with stdin closed (`< /dev/null`). From 0.18 it
prints the files it wrote and exits 0. Before 0.18:

| SDK | What it prints | Exit |
| --- | --- | --- |
| Python (`uv run tracepanel mcp install`), `tracepanel-agent mcp install` | `tracepanel-agent: unknown option install` and the usage | 2 |
| JavaScript (`npx @tracepanel/js mcp install`), Go (`go run …/cmd/tracepanel mcp install`) | `tracepanel-agent mcp: connection closed: initialize request` | 1 |

JavaScript and Go ignore `install` and start the MCP server, which waits for
a client on stdin: without `< /dev/null` the command never returns. Either
answer means: write the config by hand, as below.

## The command

| SDK | `command` | `args` |
| --- | --- | --- |
| Python with uv | `uv` | `["run", "tracepanel", "mcp"]` |
| Python without uv | `.venv/bin/tracepanel` (the project's virtualenv) | `["mcp"]` |
| JavaScript | `npx` | `["@tracepanel/js", "mcp"]` |
| Go | `go` | `["run", "github.com/tracepanel/tracepanel-go/cmd/tracepanel", "mcp"]` |
| Java, Kotlin, anything else | `tracepanel-agent` | `["mcp"]` |

The coding agent must find the command on its `PATH`; if it can't, give the
full path to the program. The examples below use the Python one with uv.

## The configs

Write `.mcp.json` for Claude Code, and the others for the clients the project
uses (it has their folder: `.cursor/`, `.vscode/`, `.codex/`) or the user
names. When the file exists, add only the `tracepanel` entry: keep the other
servers, keys and comments as they are. An existing `tracepanel` entry is
replaced.

Claude Code, `.mcp.json` (or `claude mcp add --scope project tracepanel --
uv run tracepanel mcp`, which writes the same):

```json
{
  "mcpServers": {
    "tracepanel": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "tracepanel", "mcp"]
    }
  }
}
```

Cursor, `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "tracepanel": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "tracepanel", "mcp"]
    }
  }
}
```

VS Code, `.vscode/mcp.json` (the key is `servers`):

```json
{
  "servers": {
    "tracepanel": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "tracepanel", "mcp"]
    }
  }
}
```

Codex, `.codex/config.toml` (read only in a trusted project):

```toml
[mcp_servers.tracepanel]
command = "uv"
args = ["run", "tracepanel", "mcp"]
```

Check the command starts: `uv run tracepanel mcp < /dev/null` (with the
project's command) prints `tracepanel-agent mcp: connection closed:
initialize request` and exits; an error about a missing program or package
means the command is wrong.

## The tools before 0.18

The 0.17 server only reads: `find_traces`, `get_trace`, `get_profile`,
`wait_for_trace`, `compare_traces`, `list_issues`, `get_issue`,
`list_endpoints`, `list_calls`, `search_logs`. `request`, `request_write`,
`check`, `baseline_save` and `report` came with 0.18, as did the
`tracepanel-agent check` command line. Without them, make the request with
curl, then `wait_for_trace` (or `find_traces`) for its trace, `get_trace` to
read it and `compare_traces` for before and after.
