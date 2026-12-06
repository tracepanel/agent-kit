# Go

Signs: `go.mod`; `net/http`, `github.com/gin-gonic/gin`, `github.com/labstack/echo/v4`
(or `/v5`), `database/sql`, `github.com/jackc/pgx/v5`, `gorm.io/gorm`,
`github.com/redis/go-redis/v9` in `go.mod`. Needs Go 1.26+.

## Install

`<version>`: the latest release from tracepanel.dev/docs/go (v0.17.0 at the
time of writing). Every `tracepanel-go` module goes at the same version.

```bash
go get github.com/tracepanel/tracepanel-go@<version>
# only the integrations the app uses:
go get github.com/tracepanel/tracepanel-go/gintrace@<version>    # gin
go get github.com/tracepanel/tracepanel-go/echotrace@<version>   # Echo v4 (echo5trace for v5)
go get github.com/tracepanel/tracepanel-go/pgxtrace@<version>    # pgx pool/conn
go get github.com/tracepanel/tracepanel-go/gormtrace@<version>   # GORM v2
go get github.com/tracepanel/tracepanel-go/redistrace@<version>  # go-redis v9
echo ".tracepanel/" >> .gitignore
```

The core module has no dependencies. No OpenTelemetry packages are needed.

## Wire it

A working setup looks like (net/http `ServeMux`, `database/sql`, outgoing HTTP):

```go
// main.go
import tracepanel "github.com/tracepanel/tracepanel-go"

db, err := sql.Open(tracepanel.Driver("sqlite"), dsn) // or "pgx", "postgres", "mysql", ...
client := &http.Client{Timeout: 10 * time.Second, Transport: tracepanel.WrapTransport(nil)}
mux := http.NewServeMux()
mux.HandleFunc("GET /api/catalog/products/{slug}", app.getProduct)
log.Fatal(http.ListenAndServe(addr, tracepanel.WrapHandler(mux)))
```

```go
// a transaction: calls and logs made with ctx go under it
tx, err := a.db.BeginTx(ctx, nil)
ctx = tracepanel.TxContext(ctx, tx)
```

A working setup looks like (gin + GORM + go-redis):

```go
// main.go
import (
	"github.com/tracepanel/tracepanel-go/gintrace"
	"github.com/tracepanel/tracepanel-go/gormtrace"
	"github.com/tracepanel/tracepanel-go/redistrace"
)

db, err := gorm.Open(postgres.Open(dsn), &gorm.Config{})
if err := db.Use(gormtrace.Plugin()); err != nil {
	log.Fatal(err)
}
rdb := redis.NewClient(&redis.Options{Addr: redisAddr})
redistrace.Instrument(rdb)

router := gin.New()
router.Use(gintrace.Middleware(), gin.Recovery()) // Tracepanel's middleware first
```

Other routers and drivers:

```go
// Echo v4 (Echo v5: echo5trace.Middleware())
e := echo.New()
e.Use(echotrace.Middleware())

// chi, gorilla and other net/http routers: name the route via Config.Route
tracepanel.Setup(tracepanel.Config{
	Route: func(r *http.Request) string { return chi.RouteContext(r.Context()).RoutePattern() },
})
router.Use(tracepanel.Middleware)

// pgx's own interface (pgxpool / pgx.Conn)
config, err := pgxpool.ParseConfig(dsn)
config.ConnConfig.Tracer = pgxtrace.Tracer()
pool, err := pgxpool.NewWithConfig(ctx, config)

// sql.OpenDB with a connector
db := sql.OpenDB(tracepanel.WrapConnector(stdlib.GetConnector(*config)))
```

Every query, Redis command, log record and HTTP call must get the request's
context: `db.QueryContext(r.Context(), ...)`, `db.WithContext(ctx)`,
`rdb.Get(ctx, key)`, `http.NewRequestWithContext(ctx, ...)`,
`slog.InfoContext(ctx, ...)`. In gin pass `c.Request.Context()`, in Echo
`c.Request().Context()`.

## Run

```bash
go run .
```

Tracepanel records only under `go run`, with `TRACEPANEL_ENABLED=1`, or with
`Config.Enabled`. A `go build` binary records nothing; run it through the
SDK's command:

```bash
go install github.com/tracepanel/tracepanel-go/cmd/tracepanel@<version>
go build -o shop . && tracepanel run ./shop
tracepanel dev -- ./shop     # same, plus the console on http://127.0.0.1:8765/
```

The agent: the first request starts it. The first time, the SDK downloads the
agent of its own version from npm, checks its SHA-512 and caches it in
`~/.cache/tracepanel/` (`TRACEPANEL_CACHE_DIR`, `$XDG_CACHE_HOME/tracepanel`,
`%LOCALAPPDATA%\tracepanel` on Windows). Offline it runs `tracepanel-agent`
from `PATH`. Mirror: `TRACEPANEL_NPM_REGISTRY`; proxy: `HTTPS_PROXY`.

## Confirm traces

`curl -i` any route of the app (e.g. `http://127.0.0.1:8080/api/...`).

- The response carries `Tracepanel-Id`, `Server-Timing` and `Tracepanel-Url`.
  `Tracepanel-Url` is the trace in the console. The console is served by the
  agent on `127.0.0.1` on a port of its own, not on the app's port
  (`tracepanel dev` gives the fixed port 8765).
- HTML pages get a badge in the corner that opens the panel.
- The store is `.tracepanel/` in the directory the app runs from
  (`TRACEPANEL_DIR` moves it); the agent's log is `.tracepanel/agent.log`.
- The MCP tool `find_traces` lists the request.

## MCP command

The agent sits in the user cache, off `PATH`, so use the SDK's `tracepanel`
command from the project directory:

```bash
go install github.com/tracepanel/tracepanel-go/cmd/tracepanel@<version>
claude mcp add --scope project tracepanel -- tracepanel mcp
```

JSON config: `"command": "tracepanel"`, `"args": ["mcp"]`. Without installing:
`go run github.com/tracepanel/tracepanel-go/cmd/tracepanel@<version> mcp`.
`--values` adds SQL parameters and local variables to answers. If the coding
agent can't find `tracepanel` (`$(go env GOPATH)/bin` not on its `PATH`), give
the full path.

## Pitfalls

- No context, no trace: `http.Get(url)`, `slog.Info(...)`, `db.Query(...)`
  without ctx and GORM calls without `WithContext(ctx)` are not recorded.
- A built binary (Docker, `go build`) records nothing unless started with
  `tracepanel run` or `TRACEPANEL_ENABLED=1`. `TRACEPANEL_ENABLED=0` always wins
  (useful for seed/one-off commands under `go run`).
- With `Config.Enabled`, call `tracepanel.Setup(...)` before `tracepanel.Driver`,
  or the database isn't recorded. The gin/Echo middleware takes no `Config`:
  call `tracepanel.Setup` before adding it.
- GORM: `gormtrace.Plugin()` or `tracepanel.Driver("pgx")` as the dialector's
  `DriverName`, not both.
- chi/gorilla without `Config.Route`: requests are named by path (`GET /books/42`).
- Fiber (fasthttp) is not supported.
- A program without an HTTP server calls `tracepanel.Setup()` first and
  `tracepanel.Flush(time.Second)` before it exits.
