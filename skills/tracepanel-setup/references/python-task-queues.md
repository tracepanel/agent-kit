# Python task queues

Signs: `celery`, `rq` / `django-rq`, `huey`, `django-q2`, `dramatiq`,
`faststream` in pyproject.toml / requirements; a `celery.py`, `RQ_QUEUES`,
`HUEY`, `Q_CLUSTER` in settings, or `@dramatiq.actor` / a FastStream broker.

## Install

`uv add "tracepanel[<extra>]"` (uv.lock present), else `pip install "tracepanel[<extra>]"`.
Extras: `celery`, `rq`, `huey`, `django-q2`, `dramatiq`, `faststream`; combine
with the web framework, e.g. `tracepanel[fastapi,sqlalchemy]`.

## How a worker gets Tracepanel

- Django project: `INSTALLED_APPS += ["tracepanel.django"]` (see django.md) and
  `DEBUG = True`. Start the worker as usual; every task run is a trace. No line
  in the task modules.
- Without changing settings, with `DEBUG` off, or outside Django: prefix the
  worker with `tracepanel run`. Every integration turns on as the code imports
  its library.
- Web and worker must both be on: the request records the enqueue span, the
  worker records the run and links it back.

## Confirm (all queues)

Hit an endpoint that enqueues. The request's call tree shows the enqueue step.
The worker prints one line per run with a link:

```text
tracepanel ▸ task newsletter.tasks.send_digest · success · 230 ms · 14 queries → http://127.0.0.1:52811/#/t/01M4…
```

The link works with no web server running. The console's Tasks page lists runs;
`.tracepanel/` sits in the project root (`BASE_DIR` for Django). MCP:
`find_traces` with `kind:task` (e.g. `kind:task state:FAILURE since:1h`) shows the
run; `get_trace` on the request shows its related tasks.

## Celery

- Wire: nothing for Tracepanel in the Celery app; the usual Django one:

```python
# config/celery.py
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
app = Celery("config")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
```

- Run:

```bash
python manage.py runserver 8000
celery -A config worker -l info            # tracepanel.django + DEBUG
celery -A config beat -l info              # beat-sent runs count as scheduled
tracepanel run celery -A config worker     # no settings change / non-Django
```

- Confirm: link carried in the message headers; eager tasks link to the caller span.
- Pitfall: `ignore_tasks` (e.g. `["celery.backend_cleanup"]`) to drop noise.

## RQ

- django-rq: `"django_rq"` + `RQ_QUEUES` + `tracepanel.django`; nothing else.

```bash
python manage.py runserver 8000
python manage.py rqworker default --with-scheduler
```

- Plain rq (no Django): run both sides under `tracepanel run`, e.g.
  `tracepanel run rq worker default` and `tracepanel run uvicorn app.main:app`.
- Confirm: link stored in `job.meta`. The worker forks per job; the trace is
  written before the job process exits. `Queue(is_async=False)` runs inline,
  linked to the caller.
- Pitfall: a plain `rq.Queue` enqueue inside `atomic()` doesn't wait for COMMIT
  (django-rq does); Tracepanel reports it as an issue.

## Huey (djhuey)

- Wire: `"huey.contrib.djhuey"` + `HUEY = {...}` + `tracepanel.django`.

```python
# config/settings.py
HUEY = {
    "name": "shop",
    "huey_class": "huey.PriorityRedisHuey",
    "url": "redis://localhost:6379/0",
    "immediate": False,  # djhuey runs tasks inline when DEBUG is on
    "consumer": {"workers": 4, "worker_type": "thread"},
}
```

```bash
python manage.py runserver 8000
python manage.py run_huey
```

- Confirm: link waits in Huey's storage under `tracepanel:<task id>` until the
  task starts.
- Pitfall: without `"immediate": False`, `DEBUG = True` puts djhuey in immediate
  mode: tasks run inside the request (still traced, linked to the caller span),
  never through the consumer.

## django-q2

- Wire: `"django_q"` + `Q_CLUSTER = {...}` + `tracepanel.django`; nothing else.

```bash
python manage.py runserver 8000
python manage.py qcluster
```

- Confirm: `async_task` / `schedule` are the enqueue. No headers: the agent links
  run to enqueue by task id once it has both. A `hook` is its own trace linked to
  its task's. `sync=True` runs inline, linked to the caller.

## Dramatiq

- Wire: nothing in code; both processes under `tracepanel run`.

```bash
tracepanel run uvicorn app.main:app --port 8000
tracepanel run dramatiq app.tasks --processes 1 --threads 2
```

- Confirm: link carried in the message options; pipelines and groups show as a
  workflow on the trace page.

## FastStream

- Wire: nothing in code. With FastStream's FastAPI router
  (`app.include_router(router)`), subscribers run in the API process, so one
  command covers both:

```bash
tracepanel run uvicorn app.main:app --port 8000
```

- Confirm: each handled message is a task trace named after the handler, with
  broker and queue/topic; a publish carries `traceparent` in the message headers,
  so the handler's trace links to the request that published.
- Works on Kafka, RabbitMQ, NATS and Redis brokers.

## Pitfalls (all)

- Worker management commands (`rqworker`, `run_huey`, `qcluster`, `runworker`,
  `db_worker`, ...) are not traced as commands themselves (`ignore_commands`);
  their tasks are.
- The agent picks a free port each start, so the worker's link port changes.
