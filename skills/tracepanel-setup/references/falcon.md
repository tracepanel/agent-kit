# Falcon

Signs: `falcon` in `pyproject.toml` or `requirements*.txt`;
`app = falcon.App(...)` (WSGI) or `falcon.asgi.App(...)` (ASGI) with
`app.add_route(...)`; served by gunicorn (WSGI) or uvicorn (ASGI).

## Install

```bash
uv add "tracepanel[falcon,sqlalchemy]"     # uv.lock present
pip install "tracepanel[falcon,sqlalchemy]"  # otherwise
```

Extras only pin the oldest supported versions (Falcon 4.0, SQLAlchemy 2.0);
plain `tracepanel` works too.

## Wire it

Two ways. Prefer the first: it needs no code change.

1. No code change: start the server under `tracepanel run`. Tracepanel installs
   itself on each Falcon app as it is created, and turns on SQLAlchemy, the
   HTTP clients and logging as the code imports them.
2. In code: `tracepanel.falcon.install(app, enabled=True)`. It installs in
   place: the app is still the object the server serves.

A working setup looks like:

```python
# app/main.py: nothing to add for `tracepanel run`
import falcon

from app.web import SessionManager

app = falcon.App(middleware=[SessionManager()])
products = Products()
app.add_route("/api/catalog/products", products)
app.add_route("/api/catalog/products/{slug}", products, suffix="one")
```

```python
# app/main.py: the in-code way
import falcon

import tracepanel.falcon

app = falcon.App()
tracepanel.falcon.install(app, enabled=True)
```

The ASGI app, `falcon.asgi.App`, works the same, with
`tracepanel.falcon.install(app)` or `tracepanel run uvicorn app:app`.

## Run

```bash
# WSGI under gunicorn
uv run tracepanel run gunicorn app.main:app --bind 127.0.0.1:8000 --threads 8 --reload
# ASGI under uvicorn
uv run tracepanel run uvicorn app.main:app --port 8000
```

Without uv, drop `uv run`. Falcon has no debug mode, so Tracepanel is on only
under `tracepanel run`, with `TRACEPANEL_ENABLED=1`, or with
`install(app, enabled=True)`.

## Confirm traces

1. Make a request to a real route: `curl -s http://127.0.0.1:8000/<route>`.
2. Open `http://127.0.0.1:8000/__tracepanel__/`: the request is listed, named
   after the route's URI template, such as `GET /posts/{post_id}`, with the
   responder as a `view` span, such as `app.resources.PostResource.on_get`.
3. A `.tracepanel/` directory appears in the project root (the store).
4. With the MCP server connected, `find_traces` lists the request.

## Pitfalls

- `tracepanel.falcon.install(app)` without `enabled=True`, outside
  `tracepanel run` and without `TRACEPANEL_ENABLED=1` stays off: there is no
  debug mode to turn it on.
- Falcon has no Swagger or HTML pages of its own; the console at
  `/__tracepanel__/` is where its requests show.
- A responder that runs a Strawberry operation names the request after the
  operation, such as `GraphQL query PostList`.
- Requests under `/health*`, `/static/*`, `/media/*` and `/favicon.ico` are not
  traced by default (`ignore_paths`). Test with a real route.
- The agent ships as a wheel for common platforms only; elsewhere `tracepanel`
  installs without it (`pip install tracepanel-agent` builds it, needs Rust).
