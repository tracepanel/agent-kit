# Angular

Signs: `@angular/core` in `package.json`; `angular.json`;
`src/app/app.config.ts` (standalone) or `src/app/app.module.ts` (NgModule);
served by `ng serve`. The API is a separate backend.

`provideTracepanel()` records the pages in the browser and puts the panel on
them. The backend records its own requests with its own SDK (Spring Boot,
Micronaut, Django, FastAPI, Express, ...); set it up from that stack's
reference. Angular 20+, zoneless or Zone.js.

## Install

In the Angular app, by its lockfile:

```bash
npm install -D @tracepanel/js
```

A devDependency works: a production build leaves Tracepanel out of the
bundle.

## Wire it

A working setup looks like:

```ts
// src/app/app.config.ts
import { provideHttpClient } from "@angular/common/http";
import { ApplicationConfig, provideBrowserGlobalErrorListeners } from "@angular/core";
import { provideRouter } from "@angular/router";
import { provideTracepanel } from "@tracepanel/js/angular";
import { routes } from "./app.routes";

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes),
    provideHttpClient(),
    provideTracepanel({ service: "store-web" }),
  ],
};
```

An NgModule app adds `provideTracepanel({ service: "store-web" })` to the
root module's `providers`.

The panel talks to the console at `/__tracepanel__/` on the page's origin,
so `ng serve` must proxy it with the API. A backend that serves its own
console (Python, Java, Next.js) gets both paths:

```js
// proxy.conf.mjs
const target = process.env.API_URL ?? "http://127.0.0.1:8080";

export default {
  "/api/**": { target, changeOrigin: false },
  "/__tracepanel__/**": { target, changeOrigin: false, ws: true },
};
```

```json
// angular.json, projects.<app>.architect.serve
"options": { "proxyConfig": "proxy.conf.mjs" }
```

(Or `ng serve --proxy-config proxy.conf.json` with the same entries in JSON.)

An Express, Fastify or other Node.js backend serves no console; its agent
does. Start the agent in the backend's directory first, then proxy to it
with the prefix taken off:

```bash
npx @tracepanel/js dev   # console on http://127.0.0.1:8765/
```

```json
{
  "/api": { "target": "http://127.0.0.1:3000" },
  "/__tracepanel__": {
    "target": "http://127.0.0.1:8765",
    "pathRewrite": { "^/__tracepanel__": "" }
  }
}
```

An API on another origin, called directly rather than through the proxy:
`provideTracepanel({ service: "store-web", propagateTo: ["http://127.0.0.1:8000"] })`,
and that API's CORS must allow the `traceparent` and `X-Tracepanel-Profile`
headers.

## Run

```bash
# the backend, with its SDK on (see its reference)
npm start   # ng serve, with the proxy config
```

Works in a development build (`ng serve`). In a production build, and on the
server under SSR, it does nothing.

## Confirm traces

- Open the app on `ng serve`'s address: the badge shows; a click that calls
  the API shows as `/books/:id › click "Borrow"` with its calls under it.
- The console opens on the same origin: `http://localhost:4200/__tracepanel__/`.
- The page contains `script[data-tracepanel-api]`.
- The backend's `.tracepanel/` store fills; the MCP `find_traces` tool lists
  the API request and the page's view.

## Pitfalls

- No `/__tracepanel__` proxy entry: no panel, and the page's traces have
  nowhere to go.
- Node backend: forgetting `pathRewrite`, or not starting `tracepanel dev`
  before the backend.
- Errors your code catches itself stay out; pass them to `report()` from
  `@tracepanel/js/angular` to fail the click.
- Keep `ng serve` on `localhost` (the default): through the proxy the
  backend sees the proxy's address, so the console would answer other
  machines.
