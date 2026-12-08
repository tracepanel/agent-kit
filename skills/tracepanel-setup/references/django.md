# Django

Signs: `manage.py`, a `settings.py` with `INSTALLED_APPS`, `django` in
pyproject.toml / requirements. Supported: Django 5.2, 6.0, 6.1 on Python 3.11+
(Django 6.x needs Python 3.12+).

## Install

`uv add django-tracepanel` (uv.lock present), else `pip install django-tracepanel`.
Same as `tracepanel[django]`. `django-tracepanel` has no extras: the ones that
pin minimum versions are on `tracepanel`, e.g. `uv add 'tracepanel[django,ninja]'`
(`drf`, `ninja`, `strawberry`, `channels`, `celery`, ...; Graphene, pyodbc,
pymssql: none).

## Wire it (classic)

A working setup looks like:

```python
# config/settings.py
DEBUG = True
INSTALLED_APPS = [...]  # django.contrib.*, your apps
if DEBUG:
    INSTALLED_APPS += ["tracepanel.django"]
```

Nothing else: no middleware entry, no `urls.py` include, stock `wsgi.py` /
`asgi.py`. The app puts its middleware first and serves `/__tracepanel__/`.

## Run

```bash
python manage.py runserver 8000                       # WSGI
uvicorn config.asgi:application --port 8000           # ASGI (also Daphne, Granian)
tracepanel run python manage.py runserver 8000        # no settings change, or DEBUG off
```

On when `DEBUG = True`, under `tracepanel run`, or with `TRACEPANEL_ENABLED=1`.
The first terminal line reads `tracepanel ▸ on (DEBUG) · Django · ... → console at /__tracepanel__/`.

## Confirm traces

Open any page: a badge appears bottom right. `http://127.0.0.1:8000/__tracepanel__/`
lists the request. `.tracepanel/` appears in `BASE_DIR`. The MCP `find_traces`
tool returns the request (e.g. query `route:/api/*`).

## Pitfalls

- `TRACEPANEL_ENABLED` wins over `DEBUG`: `TRACEPANEL_ENABLED=0 python manage.py migrate`
  for a command you don't want traced.
- `tracepanel config` doesn't read Django settings: it shows `enabled = false`
  even when Tracepanel is on.
- Settings: `TRACEPANEL = {...}` dict, `[tool.tracepanel]` in pyproject.toml, or
  `TRACEPANEL_<NAME>` env vars (env wins).

## DRF

- Wire/Run: classic, runserver. No `REST_FRAMEWORK` change.
- Confirm: the view is the ViewSet action (`ProductViewSet.list`) with `drf auth`,
  `drf permissions`, `drf validate`, `drf serialize` steps
  (off: `TRACEPANEL_DRF_ENABLED=false`).

## django-ninja

- Wire: classic. Run: `uvicorn config.asgi:application --port 8000` (async views
  stay async) or runserver.
- Confirm: view named after the operation function; auth, validation (422
  errors), serialization as steps. Swagger at `/api/docs` gets the badge.

## HTMX (django-htmx)

- Wire/Run: classic next to `"django_htmx"` and `HtmxMiddleware`; runserver.
- Confirm: each htmx XHR shows on the badge and in the panel's list for the page,
  with what sent it and the `HX-*` headers. Redirects and full pages swapped
  into a fragment are reported as issues.

## SPA (Django API + Vite frontend on another origin)

- Wire backend: classic, plus CORS so the browser can read Tracepanel's headers
  and send the trace context:

```python
# backend/config/settings.py
from corsheaders.defaults import default_headers

FRONTEND_ORIGIN = "http://localhost:5173"
CORS_ALLOWED_ORIGINS = [FRONTEND_ORIGIN]
CORS_ALLOW_CREDENTIALS = True
# Without this the browser hides Tracepanel's headers from fetch/XHR.
CORS_EXPOSE_HEADERS = ["Tracepanel-Id", "Tracepanel-Url", "Server-Timing"]
# The page's calls carry traceparent (and X-Tracepanel-Profile while Profile is on).
CORS_ALLOW_HEADERS = (*default_headers, "traceparent", "x-tracepanel-profile")
CSRF_TRUSTED_ORIGINS = [FRONTEND_ORIGIN]
```

- Wire frontend: `npm install @tracepanel/js`, then the Vite plugin (no script
  tag in `index.html`):

```ts
// frontend/vite.config.ts
import { tracepanel } from "@tracepanel/js/vite";
export default defineConfig({
  plugins: [tracepanel({
    console: "http://localhost:8000/__tracepanel__/",
    browser: { service: "shop-web", propagateTo: ["http://localhost:8000"] },
  })],
});
```

- Run: `python manage.py runserver 8000` in `backend/`, `npm run dev` in `frontend/`.
- Confirm: the badge on the Vite page (`http://localhost:5173/`) lists the API
  calls; the console's Pages shows views/clicks linked to Django's traces.
  The store is `backend/.tracepanel/`.
- Pitfall: `propagateTo` must name the API origin, and that origin's CORS must
  allow `traceparent`, or calls don't link to the page.

## MSSQL (mssql-django on pyodbc)

- Wire/Run: classic; `"ENGINE": "mssql"` as usual. Raw `pymssql` / pyodbc
  queries outside the ORM are recorded too. uvicorn or runserver.
- Confirm: SQL spans in the trace; Explain shows SQL Server's estimated plan
  (`SHOWPLAN_ALL`, the statement is not run).

## GraphQL: Strawberry

- Wire: classic; install `tracepanel[strawberry]`. No `extensions=[...]` on the
  schema: Tracepanel adds itself.

```python
# config/urls.py
from strawberry.django.views import AsyncGraphQLView
path("graphql/", csrf_exempt(AsyncGraphQLView.as_view(schema=schema))),
```

- Run: `uvicorn config.asgi:application --port 8000` (async resolvers need ASGI).
- Confirm: traces named `GraphQL query PostList`, resolvers as spans, errors
  returned with HTTP 200 still recorded. Console has a GraphQL page per operation.

## GraphQL: Graphene (graphene-django)

- Wire/Run: classic, runserver (the view is sync). No `MIDDLEWARE` in
  `GRAPHENE = {"SCHEMA": ...}`: Tracepanel patches every `GraphQLView`.
- Confirm: same naming as Strawberry, plus `parse` / `validate` spans; a
  `batch=True` view gives one trace with a span per operation.
- Pitfall: Graphene pins graphql-core < 3.3, Strawberry needs 3.3: not both in one env.

## Channels (Daphne, WebSockets, runworker)

- Wire: `tracepanel[channels]`; classic `INSTALLED_APPS` line. In `asgi.py`
  build Django's app before importing consumers, so apps (Tracepanel included)
  are set up first:

```python
# config/asgi.py
django_asgi = get_asgi_application()
from chat.routing import websocket_urlpatterns, worker_channels  # noqa: E402
application = ProtocolTypeRouter({"http": django_asgi, "websocket": ..., "channel": ChannelNameRouter(worker_channels)})
```

- Run: `python manage.py runserver 8000` (`"daphne"` first in `INSTALLED_APPS`)
  and `python manage.py runworker thumbnails reports` for worker channels.
- Confirm: each WebSocket event (connect, receive, layer message, disconnect)
  is its own trace linked to the connect. `channel_layer.send("thumbnails", ...)`
  is a `task.enqueue` span, its handling a `task` trace (`find_traces` with
  `kind:task`); the worker prints a trace link per run.
- Pitfall: server and `runworker` are two processes: use channels-redis, not
  the in-memory layer.
