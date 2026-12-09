# One store for all the services

One agent serves one store: it holds `<store>/agent.lock` while it runs, and
writes its addresses to `<store>/agent.addr` and `<store>/console.addr`. An
SDK reads them there, and starts the agent when none answers. So every
service that names the same store directory sends to the same agent, and
whichever starts first starts it. Nothing else is shared or configured.

The store is `.tracepanel/` in the workspace, the folder holding the repos.
Each SDK takes the directory as a path, absolute or relative to the app's
root (its working directory unless the table says otherwise). A repo one
level down uses `../.tracepanel`; one two levels down (`services/api`),
`../../.tracepanel`. Check it against where the app really starts: a Gradle
module runs in its own folder, Django's root is `BASE_DIR`.

| SDK | The store | The app's name | Relative to |
| --- | --- | --- | --- |
| Python | `dir = "../.tracepanel"` under `[tool.tracepanel]` in `pyproject.toml` (or `tracepanel.toml`), or `TRACEPANEL_DIR` | `service`, or `TRACEPANEL_SERVICE`; default the root folder's name | `root`: the working directory; Django's `BASE_DIR` |
| JavaScript (Node, Bun, Next.js, Nuxt, NestJS, Express) | `TRACEPANEL_DIR` in the environment of the dev command | `TRACEPANEL_SERVICE`; default `name` in `package.json` | `TRACEPANEL_ROOT`, else the working directory |
| JavaScript, Vite plugin (a SPA) | `TRACEPANEL_DIR`, or the plugin's `dir` option for the folder that holds the store (`tracepanel({ dir: ".." })`) | `browser: { service }` in the plugin's options (`tracepanel({ browser: { service: "web" } })`) | Vite's root; a relative store is looked for from there up |
| Go | `TRACEPANEL_DIR`, or `StoreDir` in `tracepanel.Setup(tracepanel.Config{...})` | `TRACEPANEL_SERVICE` or `Service`; default the executable's name | the working directory |
| Java, Kotlin | `TRACEPANEL_DIR`, or `tracepanel.dir` in `application.properties`/`.yml` (Spring Boot) or `application.conf` (Ktor) | `TRACEPANEL_SERVICE` or `tracepanel.service`; default `spring.application.name`, Ktor's `ktor.application.id` | `TRACEPANEL_ROOT`, else the working directory |

Prefer what the repo commits, so the whole team gets it:

- Python: the `[tool.tracepanel]` section. Not Django's `TRACEPANEL` dict:
  `tracepanel mcp` and the other commands don't read Django's settings, so
  the MCP server would look in the repo's own `.tracepanel/`.
- JavaScript: the dev script, as
  `"dev": "TRACEPANEL_DIR=../.tracepanel node --import @tracepanel/js/register server.js"`
  (a Windows team uses `cross-env`), or the `.env` the dev setup loads.
- Go: the Makefile, `.envrc` or run configuration that starts `go run`.
- Java: `application-dev.properties` (or the dev profile's file), so it stays
  out of production.

The workspace's own `.envrc` (direnv), with an absolute path, covers every
repo at once when the team uses direnv:
`export TRACEPANEL_DIR="$PWD/.tracepanel"`.

## The same version everywhere

The agent that runs is the one the first service started, from its own SDK.
Install the same Tracepanel version in every repo, so the agent, the store's
format (`traces.v25.sqlite3`: the number is the format) and the MCP server
agree. Each SDK runs the agent of its own minor version (Python and
JavaScript install it, Go and Java download it).

Java is the exception for now: its SDK is at 0.16 until its next release,
and the agent of 0.16 writes the store as `traces.v24.sqlite3`. With Java
services in the workspace, either give them a store of their own (their own
`.tracepanel/`, and the 0.16 agent's MCP server in their repo), or start the
shared agent of 0.18 yourself before any service, as
[docker.md](docker.md) shows, so the Java services send to it. A 0.16 agent
that starts first serves its v24 store, and the 0.18 MCP server sees no
traces.

## OTLP

A service without a Tracepanel SDK, such as an Apollo Router or an app that
exports with OpenTelemetry, sends its spans to the agent's OTLP address,
`127.0.0.1:4318` by default: `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318`.
One shared agent takes the one port. `TRACEPANEL_OTLP=HOST:PORT` (or `off`),
in the environment of the services that may start the agent, moves it.

## Check it

After the first request, `<workspace>/.tracepanel/` holds `agent.addr` and
`console.addr`, and no repo has a `.tracepanel/` of its own with a newer
`agent.addr`. A repo that does was started without the setting: fix it, stop
that repo's agent (its PID is the one serving `<repo>/.tracepanel`, as
`ps -ef | grep "tracepanel-agent --dir"` shows) and start the service again.
