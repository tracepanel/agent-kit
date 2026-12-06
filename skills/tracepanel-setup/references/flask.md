# Flask

Signs: `flask` in `pyproject.toml` or `requirements*.txt`; `app = Flask(__name__)`
or an app factory `create_app()`; started with `flask --app <module> run` or
`app.run()`. Often `flask-sqlalchemy` (`db = SQLAlchemy(...)`) and
`flask-login`.

## Install

```bash
uv add "tracepanel[flask,sqlalchemy]"     # uv.lock present
pip install "tracepanel[flask,sqlalchemy]"  # otherwise
```

Extras only pin the oldest supported versions (Flask 3.0, SQLAlchemy 2.0);
plain `tracepanel` works too.

## Wire it

Two ways. Prefer the first: it needs no code change.

1. No code change: start the dev server under `tracepanel run`. Tracepanel
   installs itself on each `Flask()` app as it is created, and turns on
   SQLAlchemy (Flask-SQLAlchemy included), Jinja, the HTTP clients and logging
   as the code imports them.
2. In code: `tracepanel.flask.install(app)`, on only in debug mode.

A working setup looks like:

```python
# app/main.py: nothing to add for `tracepanel run`
from flask import Flask

from app.models import DATABASE, db

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DATABASE}"
db.init_app(app)
```

```python
# app/models.py: Flask-SQLAlchemy is recorded as is
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base, session_options={"expire_on_commit": False})
```

```python
# app/main.py: the in-code way
from flask import Flask

import tracepanel.flask

app = Flask(__name__)
app.config["TRACEPANEL"] = {"slow_sql_ms": 50}  # optional settings
tracepanel.flask.install(app)
```

## Run

```bash
uv run tracepanel run flask --app app.main run --port 8000 --debug   # uv
tracepanel run flask --app app.main run --port 8000 --debug          # pip / venv
```

`tracepanel run` sets `TRACEPANEL_ENABLED=1`, so it is on even without
`--debug`; `--debug` keeps Werkzeug's debugger and reloader. With the in-code
way, Tracepanel is on in debug mode only: `flask --app app.main run --debug`,
`app.run(debug=True)`, or `TRACEPANEL_ENABLED=1`.

## Confirm traces

1. Make a request to a real route: `curl -s http://127.0.0.1:8000/<route>`. An
   HTML page shows the badge in its corner; click it to open the panel.
2. Open `http://127.0.0.1:8000/__tracepanel__/`: the request is listed, named
   after its URL rule, blueprints included, such as
   `GET /api/catalog/products/<slug>`.
3. A `.tracepanel/` directory appears in the project root (the store).
4. With the MCP server connected, `find_traces` lists the request.

## Pitfalls

- In-code `install(app)` outside debug mode (and without `tracepanel run` or
  `TRACEPANEL_ENABLED=1`) does nothing.
- With an app factory, call `tracepanel.flask.install(app)` inside the factory
  on the app it returns, or use `tracepanel run`, which catches every
  `Flask()` app as it is created.
- Settings go in `app.config["TRACEPANEL"]` or as keyword arguments of
  `install()`; `tracepanel config` does not see either (it reads only
  `pyproject.toml`, `tracepanel.toml` and `TRACEPANEL_*` variables).
- An unhandled error in debug mode is Werkzeug's debugger page; it carries the
  trace's headers, so the panel opens the failed request.
- Requests under `/health*`, `/static/*`, `/media/*` and `/favicon.ico` are not
  traced by default (`ignore_paths`). Test with a real route.
- The agent ships as a wheel for common platforms only; elsewhere `tracepanel`
  installs without it (`pip install tracepanel-agent` builds it, needs Rust).
