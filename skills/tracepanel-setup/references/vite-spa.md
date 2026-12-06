# Vite SPA with a separate API

Signs: a frontend with `vite` in `package.json` and `vite.config.{ts,js}`
(React, Vue, Svelte, Solid, Preact), served by `vite`; the API is another
project (`backend/`, `api/`, a Python or Java service) on another origin.

Tracepanel goes into both: the API records its requests (see that stack's
reference, such as `express.md`), and the Vite plugin puts the badge and the
panel on the SPA's pages and records the pages in the browser.

## Install

In the frontend, by its lockfile:

```bash
npm install -D @tracepanel/js
```

A devDependency is enough there: the plugin lives in `vite.config.ts` and
does nothing in a production build. A Node API installs `@tracepanel/js` as a
regular dependency in its own project.

## Wire it

The frontend. `dir` is the API project's directory, where its `.tracepanel/`
store is; `propagateTo` lists the API origins. A working setup looks like:

```ts
// frontend/vite.config.ts
import { tracepanel } from "@tracepanel/js/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [
    tracepanel({
      dir: "../backend",
      browser: { service: "books-web", propagateTo: ["http://127.0.0.1:8028"] },
    }),
  ],
});
```

Keep framework plugins, such as `react()`, in the same array.

A backend that serves its own console (Django, FastAPI, other Python, Java)
is named by its console instead of `dir`:

```ts
tracepanel({ console: "http://localhost:8000/__tracepanel__/" });
```

The API (here Express). CORS must let the SPA's origin in; the SDK adds its
headers (`Tracepanel-Id`, `Tracepanel-Name`, `Tracepanel-Url`,
`Server-Timing`) to `Access-Control-Expose-Headers` on any response that has
`Access-Control-Allow-Origin`. A working setup looks like:

```js
// backend/server.js
import cors from "cors";
import express from "express";
import { tracepanel } from "@tracepanel/js/express";

const app = express();
// The SPA on Vite's dev server calls this API from another origin.
app.use(cors({ origin: "http://127.0.0.1:8029" }));
app.use(express.json());
// The trace's id on every response; on CORS responses it is exposed to the page.
app.use(tracepanel());
```

Express's `cors()` allows the `traceparent` and `X-Tracepanel-Profile`
request headers as it is. FastAPI/Starlette: `CORSMiddleware` with
`allow_headers=["*"]`. A CORS setup that lists its allowed headers must list
both.

Several APIs into one store: start each with the same absolute
`TRACEPANEL_DIR=/path/to/.tracepanel`, point `dir` at the folder that holds
it, and list every API origin in `propagateTo`.

## Run

```bash
# the API, in its directory
node --import @tracepanel/js/register server.js
# the SPA, in the frontend directory
npm run dev   # vite
```

The plugin works on Vite's dev server only. When the page loads before the
API's first request, the plugin starts the API's agent itself.

## Confirm traces

- Open the SPA (`http://127.0.0.1:8029/`): the badge shows in the corner;
  the panel lists the page's view and each call to the API.
- The console is on Vite's origin: `http://127.0.0.1:8029/__tracepanel__/`.
  When it can't reach the agent, that address says why.
- The API's `.tracepanel/` holds the store; `curl -si` on an API route shows
  `Tracepanel-Id`, and a CORS response's `Access-Control-Expose-Headers`
  includes it.
- The MCP `find_traces` tool (run from the API's directory) lists the API
  request and the page's view.

Add `.tracepanel/` to the API's `.gitignore`.

## Pitfalls

- `dir` pointing at the frontend instead of the API project: no console, no
  store. It must be where the API's `.tracepanel/` is created.
- The panel shows the view but no API calls: the API sends no
  `Access-Control-Allow-Origin` for the SPA's origin, or a proxy strips
  `Access-Control-Expose-Headers`.
- Calls to the API not linked to the page's view: its origin is missing from
  `propagateTo`, or the API's CORS rejects the `traceparent` header.
- The console answers this machine only, even with `vite --host`.
