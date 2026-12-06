# Starlette

Signs: `starlette` in `pyproject.toml` or `requirements*.txt` without
`fastapi`; `app = Starlette(routes=[...])` in a module such as `app/main.py`;
started with `uvicorn app.main:app`. (FastAPI apps: see `fastapi.md`.)

## Install

```bash
uv add "tracepanel[starlette,sqlalchemy]"     # uv.lock present
pip install "tracepanel[starlette,sqlalchemy]"  # otherwise
```

Extras only pin the oldest supported versions (Starlette 0.40, SQLAlchemy
2.0); plain `tracepanel` works too.

## Wire it

Two ways. Prefer the first: it needs no code change.

1. No code change: start the server under `tracepanel run`. Tracepanel installs
   itself on each `Starlette()` app as it is created, and turns on SQLAlchemy,
   Jinja, the HTTP clients and logging as the code imports them.
2. In code: `app = tracepanel.asgi.install(app)`. It wraps the app and returns
   the wrapper: serve what it returns. On only with `Starlette(debug=True)`.

A working setup looks like:

```python
# app/main.py: nothing to add for `tracepanel run`
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.authentication import AuthenticationMiddleware

from app.api import api
from app.auth import BearerTokenBackend

app = Starlette(
    debug=True,
    routes=[api],
    middleware=[Middleware(AuthenticationMiddleware, backend=BearerTokenBackend())],
)
```

```python
# app/main.py: the in-code way
from starlette.applications import Starlette

import tracepanel.asgi

app = Starlette(debug=True, routes=[api])
app = tracepanel.asgi.install(app)
```

Settings in code are keyword arguments of `install()`, such as
`tracepanel.asgi.install(app, slow_sql_ms=50)`. Or `[tool.tracepanel]` in
`pyproject.toml`.

## Run

```bash
uv run tracepanel run uvicorn app.main:app --port 8000   # uv
tracepanel run uvicorn app.main:app --port 8000          # pip / venv
```

`tracepanel run` sets `TRACEPANEL_ENABLED=1`, so it is on without
`debug=True`. With the in-code way, start the server as usual; Tracepanel is on
with `Starlette(debug=True)` or `TRACEPANEL_ENABLED=1`.

## Confirm traces

1. Make a request to a real route: `curl -s http://127.0.0.1:8000/<route>`.
2. Open `http://127.0.0.1:8000/__tracepanel__/`: the request is listed, named
   after its route template, such as `GET /items/{item_id}`. Starlette has no
   Swagger, so the console is where a JSON API's requests show.
3. A `.tracepanel/` directory appears in the project root (the store).
4. With the MCP server connected, `find_traces` lists the request.

## Pitfalls

- `tracepanel.asgi.install(app)` without reassigning `app` serves the
  unwrapped app: nothing is traced.
- In-code install without `debug=True` (and without `tracepanel run` or
  `TRACEPANEL_ENABLED=1`) does nothing.
- The request's session and user are recorded from what Starlette's
  `SessionMiddleware` and `AuthenticationMiddleware` put on the request.
- A sync driver or sync SQLAlchemy session called inside an `async def`
  endpoint is marked as a blocking call (`blocking-call` issue).
- Requests under `/health*`, `/static/*`, `/media/*` and `/favicon.ico` are not
  traced by default (`ignore_paths`). Test with a real route.
- The agent ships as a wheel for common platforms only; elsewhere `tracepanel`
  installs without it (`pip install tracepanel-agent` builds it, needs Rust).
