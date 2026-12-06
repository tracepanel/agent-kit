# FastAPI

Signs: `fastapi` in `pyproject.toml` or `requirements*.txt`; `app = FastAPI(...)`
in a module such as `app/main.py`; started with `uvicorn app.main:app` (or
`fastapi dev`). GraphQL: `strawberry-graphql[fastapi]` and `GraphQLRouter`.
sqlakit: `sqlakit` and `from sqlakit import Database`.

## Install

```bash
uv add "tracepanel[fastapi,sqlalchemy]"     # uv.lock present
pip install "tracepanel[fastapi,sqlalchemy]"  # otherwise
```

Extras only pin the oldest supported versions (FastAPI 0.142, SQLAlchemy 2.0,
Strawberry 0.250); plain `tracepanel` works too. Add `strawberry` to the extras
for a Strawberry app.

## Wire it

Two ways. Prefer the first: it needs no code change.

1. No code change: start the server under `tracepanel run`. Tracepanel installs
   itself on each `FastAPI()` app as it is created, and turns on SQLAlchemy,
   Strawberry, the HTTP clients and logging as the code imports them.
2. In code: `tracepanel.fastapi.install(app)`, on only when `debug=True`.

A working setup looks like:

```python
# app/main.py: nothing to add for `tracepanel run`
from fastapi import FastAPI

from app.api import router as api

app = FastAPI(title="Store API")
app.include_router(api)
```

```python
# app/main.py: the in-code way
from fastapi import FastAPI

import tracepanel.fastapi

app = FastAPI(debug=True)
tracepanel.fastapi.install(app)
```

Settings in code are keyword arguments: `tracepanel.fastapi.install(app,
slow_sql_ms=50)`. Or `[tool.tracepanel]` in `pyproject.toml`.

### GraphQL with Strawberry

Nothing extra: no Strawberry extension, no schema change. A working setup
looks like:

```python
# app/main.py
import strawberry
from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter

app = FastAPI()
app.include_router(
    GraphQLRouter(strawberry.Schema(query=Query, mutation=Mutation), context_getter=context),
    prefix="/graphql",
)
```

Each request is named after its operation, such as `GraphQL query PostList`,
and each resolver is a span. Errors Strawberry returns with HTTP 200 are
recorded as errors. GraphiQL at `/graphql` gets the panel.

### sqlakit

Nothing extra. sqlakit runs on SQLAlchemy, so every statement and every
`@db.transaction` is recorded. A working setup looks like:

```python
# app/db.py
from sqlakit import Database
from sqlakit.orm import Model

db = Database("sqlite:///app.sqlite3")


class Base(Model):
    __abstract__ = True


Base.set_db(db)
```

See `sqlalchemy.md` for what the database layer records.

## Run

```bash
uv run tracepanel run uvicorn app.main:app --port 8000   # uv
tracepanel run uvicorn app.main:app --port 8000          # pip / venv
```

`tracepanel run` sets `TRACEPANEL_ENABLED=1`, so it is on without
`debug=True`. With the in-code way, start the server as usual; Tracepanel is on
when the app has `debug=True` or `TRACEPANEL_ENABLED=1` is set.

## Confirm traces

1. Make a request to a real route: `curl -s http://127.0.0.1:8000/<route>`,
   or "Try it out" in Swagger UI at `/docs` (it shows the badge in its corner).
   For GraphQL, POST a named operation:
   `{"query": "query PostList { posts { title } }", "operationName": "PostList"}`.
2. Open `http://127.0.0.1:8000/__tracepanel__/`: the request is listed, named
   after its route template, such as `GET /items/{item_id}`.
3. A `.tracepanel/` directory appears in the project root (the store).
4. With the MCP server connected, `find_traces` lists the request.

## Pitfalls

- In-code `install(app)` without `debug=True` (and without `tracepanel run` or
  `TRACEPANEL_ENABLED=1`) does nothing: no middleware, no patches.
- Requests under `/health*`, `/static/*`, `/media/*` and `/favicon.ico` are not
  traced by default (`ignore_paths`). Test with a real API route.
- A sync driver or sync SQLAlchemy session called inside an `async def`
  endpoint is marked as a blocking call (`blocking-call` issue). Plain `def`
  endpoints run in a thread and are not.
- A JSON-only API has no page for the badge; use Swagger UI at `/docs` or the
  console.
- The agent ships as a wheel for common platforms only; elsewhere `tracepanel`
  installs without it (`pip install tracepanel-agent` builds it, needs Rust).
