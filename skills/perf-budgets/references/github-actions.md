# Budgets in GitHub Actions

Each workflow runs the tests with Tracepanel on, so the run's traces land in
`.tracepanel/`, then holds them to the budgets in `tracepanel.toml`. The
check runs even when the tests fail (`if: ${{ !cancelled() }}`), so a slow
endpoint shows up next to a broken test. Keep the steps the project already
has (services, caches, matrix) and add the two marked ones.

## Python with uv and pytest

```yaml
# .github/workflows/tests.yml
name: tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.3.0
      - run: uv sync --locked
      # Tracepanel: a trace per test and per request the test makes
      - run: uv run pytest --tracepanel
      # Tracepanel: PASS or FAIL against tracepanel.toml, annotated on the PR
      - run: uv run tracepanel-agent check --budgets --format github
        if: ${{ !cancelled() }}
```

`pytest --tracepanel` also fails a test on the kinds of issues set in
`tracepanel_fail_on` (see the SDK's testing docs); the budgets add limits by
endpoint on top of that. With pip instead of uv, install the project and run
`pytest --tracepanel` and `tracepanel-agent check …` from the same
virtualenv: the `tracepanel` package installs `tracepanel-agent`.

## JavaScript with Vitest

```ts
// vitest.config.ts
import { defineConfig } from "vitest/config";
import { tracepanel } from "@tracepanel/js/vitest";

export default defineConfig({
  plugins: [tracepanel()],
});
```

```yaml
# .github/workflows/tests.yml
name: tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: 24
          cache: npm
      - run: npm ci
      # Tracepanel: the Vitest plugin records each test's trace
      - run: npx vitest run
      # Tracepanel: the agent comes with @tracepanel/js as @tracepanel/agent
      - run: npx --package @tracepanel/agent tracepanel-agent check --budgets --format github
        if: ${{ !cancelled() }}
```

With pnpm: `pnpm exec tracepanel-agent check …` after adding
`@tracepanel/agent` as a dev dependency (pnpm links only direct
dependencies' programs).

## Other stacks

Any job that runs the app's requests with Tracepanel on works the same: run
the integration tests (or start the app with `TRACEPANEL_ENABLED=1` and
replay a few requests with curl), then run
`tracepanel-agent check --budgets --format github` in the project root. The
agent installs from npm (`npm install -g @tracepanel/agent`) on any runner;
use the same minor version as the SDK.

## Reading the result

```text
FAIL  GET /api/products: 3 of 4 rules broken
  FAIL new issue: N+1: 24 similar queries · SELECT shop_review at shop/api.py:40
  FAIL sql 74 > 10 (budget GET /api/*)
  FAIL time 182 ms (baseline 31 ms, +487%)
```

With `--format github`, each broken rule is also an annotation on the pull
request, on the line the issue points at. Exit code 1 fails the job; 2 means
the check couldn't run (no `.tracepanel/` store, no traces, or a bad
`tracepanel.toml`) and fails it too.
