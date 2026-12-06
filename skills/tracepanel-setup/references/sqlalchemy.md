# SQLAlchemy

Signs: `sqlalchemy` (2.x) in `pyproject.toml` or `requirements*.txt`;
`create_engine(...)` or `create_async_engine(...)`, `sessionmaker`,
`DeclarativeBase`. Libraries on top of it count too: Flask-SQLAlchemy,
SQLModel, sqlakit.

## Install

```bash
uv add "tracepanel[sqlalchemy]"     # uv.lock present
pip install "tracepanel[sqlalchemy]"  # otherwise
```

The extra only pins SQLAlchemy 2.0 or newer. Combine it with the framework's
extra, such as `tracepanel[fastapi,sqlalchemy]`.

## Wire it

Nothing to add for SQLAlchemy itself. Once Tracepanel is on (the framework's
`install()`, `tracepanel run`, or `TRACEPANEL_ENABLED=1`), it listens on every
engine, sync and asyncio, as the code imports SQLAlchemy. Engines, sessions and
models stay as they are. A working setup looks like:

```python
# app/db.py: unchanged
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

engine = create_engine("sqlite:///app.sqlite3")
Session = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass
```

### Recorded automatically

- Every statement of every engine, sync or async, as SQL with its place in
  your code, its parameters (`capture_sql_params`) and the number of rows it
  returned.
- Each transaction and savepoint.
- Opening a connection from the pool, as a `sql.connect` span (a SQLite file
  gets none).
- N+1, duplicate, slow-query (`slow_sql_ms`), long-transaction
  (`long_transaction_ms`) and large-result (1000+ rows, no `LIMIT`) checks;
  `EXPLAIN` from the console.
- In an async endpoint, sync SQL on the event loop's thread is marked as a
  blocking call. An `AsyncSession` on an async driver is not.

### Needs a line

Only code that runs outside a request or a task, such as a script or a cron
job: SQL there has no trace to go into. Start one, and run the script under
`tracepanel run`:

```python
# scripts/nightly_import.py
import tracepanel

with tracepanel.trace("nightly import", kind="command"):
    run_import()
```

```bash
uv run tracepanel run python scripts/nightly_import.py
```

Your own steps inside a request are optional: `with tracepanel.span("price
the cart"):` or `@tracepanel.traced`. SQL inside attaches to that span.

## Run

Run the app as its framework file says (`fastapi.md`, `flask.md`,
`starlette.md`, `falcon.md`). A worker uses `tracepanel run` too, such as
`tracepanel run celery -A app worker`.

## Confirm traces

1. Make a request that reads the database.
2. Open `/__tracepanel__/` on the app: the request's call tree lists its SQL
   statements with their row counts.
3. A `.tracepanel/` directory appears in the project root (the store).
4. With the MCP server connected, `find_traces` shows the request with its SQL
   count, such as `88 ms · 3 SQL (25 ms)`.

## Pitfalls

- `sqlalchemy_enabled = false` (or `TRACEPANEL_SQLALCHEMY_ENABLED=0`) turns it
  off. Settings are read at startup: restart after changing one.
- A statement an ORM runs through a driver is recorded once, by SQLAlchemy,
  not again by the driver integration.
- SQL outside any request, task, command or `tracepanel.trace()` block is not
  recorded.
- `tracepanel config` lists `SQLAlchemy` under integrations with its state: on,
  not installed, or turned off.
