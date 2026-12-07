# Services in Docker

An SDK in a container can't start the agent on the host, nor read the store's
`agent.addr`. Run the agent on the host yourself, listening on TCP, and give
the containers its address. Services on the host keep sending to it through
the shared store, as before.

## The agent on the host

Start it from the workspace, on the shared store, with the agent of the
version the repos use (`uv run tracepanel-agent` in a Python repo, or
`npx -y @tracepanel/agent@<version>` anywhere; a JavaScript repo installed
with pnpm has no `tracepanel-agent` on its `.bin`):

```bash
tracepanel-agent --dir .tracepanel --listen tcp:127.0.0.1:7701 --serve 127.0.0.1:8765
```

- `--listen tcp:HOST:PORT`: where SDKs connect. Without it the agent listens
  on a unix socket a container can't reach.
- `--serve`: the console, at <http://127.0.0.1:8765/>.
- On Linux, a container reaches the host through Docker's bridge, not its
  loopback: listen on `tcp:0.0.0.0:7701` (keep the port closed in the
  firewall: the agent takes traces from anyone who reaches it). Docker
  Desktop and OrbStack on macOS reach the host's `127.0.0.1` through
  `host.docker.internal`.
- It runs until stopped (Ctrl-C). An SDK on the host finds it through the
  store and doesn't start another.

## The containers

| Variable | Value | Why |
| --- | --- | --- |
| `TRACEPANEL_AGENT` | `tcp:host.docker.internal:7701` | The agent elsewhere: the SDK sends there and never starts one. Python: the `agent` setting; JavaScript, Go, Java: the variable |
| `TRACEPANEL_CONSOLE_URL` | `http://host.docker.internal:8765/` | The console of that agent, for the app's own `/__tracepanel__/` and terminal links. Python: `console_url` |
| `TRACEPANEL_ENABLED` | `1` | When the container runs the app as in production: a Go binary from `go build`, Java without its dev profile, `NODE_ENV=production`, Python without debug |
| `TRACEPANEL_SERVICE` | the service's name | The image's working directory names it otherwise (`app`) |

`extra_hosts` gives `host.docker.internal` on Linux; Docker Desktop and
OrbStack have it already:

```yaml
services:
  api:
    build: ./library-api
    ports: ["8042:8042"]
    environment:
      TRACEPANEL_AGENT: tcp:host.docker.internal:7701
      TRACEPANEL_CONSOLE_URL: http://host.docker.internal:8765/
      TRACEPANEL_SERVICE: library-api
    extra_hosts:
      - "host.docker.internal:host-gateway"
```

A service that exports with OpenTelemetry sends to the agent's OTLP address
instead: start the agent with `--otlp 0.0.0.0:4318` (`127.0.0.1:4318` is
enough on macOS) and set
`OTEL_EXPORTER_OTLP_ENDPOINT=http://host.docker.internal:4318` in the
container.

The MCP server runs on the host, on the shared store, as
[mcp.md](mcp.md) says: the containers' traces are in it.

## Check

Send a request to a service on the host that calls the container's: the
container's trace shows under the call, under its `service` name, in the
console at <http://127.0.0.1:8765/> and through the MCP server. No trace from
the container: check from inside it that the agent answers, as
`docker compose exec api python -c "import socket; socket.create_connection(('host.docker.internal', 7701))"`
(or `nc -z host.docker.internal 7701`), and that the app runs with
Tracepanel on (`TRACEPANEL_ENABLED=1`).
