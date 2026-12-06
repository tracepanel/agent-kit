# Express

Signs: `express` in `package.json` dependencies; a server entry such as
`server.js` or `app.js` that calls `express()` and `app.listen()`.

## Install

Pick the package manager by the lockfile (`package-lock.json` → npm,
`pnpm-lock.yaml` → pnpm, `yarn.lock` → yarn):

```bash
npm install @tracepanel/js
```

A regular dependency. It brings the agent and OpenTelemetry's
instrumentations; install nothing else. Node.js 20.19+, Express 4.18+.

## Wire it

Two things: load `@tracepanel/js/register` before the app, and add the
middleware. A working setup looks like:

```js
// server.js
import express from "express";
import { tracepanel } from "@tracepanel/js/express";

const app = express();
app.use(express.json());
// The badge on HTML pages, the trace's headers on every response.
app.use(tracepanel());

app.use("/api/catalog", catalog);
```

```json
// package.json
{ "scripts": { "dev": "node --import @tracepanel/js/register server.js" } }
```

Without the flag, `tracepanel run` adds it (and sets `TRACEPANEL_ENABLED=1`):

```json
{ "scripts": { "dev": "tracepanel run node server.js" } }
```

GraphQL Yoga or Apollo Server on Express also take the plugin:

```js
import { createYoga, createSchema } from "graphql-yoga";
import { tracepanel } from "@tracepanel/js/express";
import { tracepanelYogaPlugin } from "@tracepanel/js/graphql";

const yoga = createYoga({
  schema: createSchema({ typeDefs, resolvers }),
  plugins: [tracepanelYogaPlugin()],
});
app.use(tracepanel());
app.use(yoga.graphqlEndpoint, yoga);
// Apollo Server: plugins: [tracepanelApolloPlugin()] from the same module.
```

A BullMQ worker is its own process and needs the same flag:

```bash
node --import @tracepanel/js/register worker.js
```

`pg`, `mysql2`, Drizzle, Knex, Sequelize, TypeORM, Mongoose/MongoDB,
`ioredis`/`redis` need no code: the `--import` hooks them as they load.

## Run

```bash
npm run dev   # node --import @tracepanel/js/register server.js
```

Tracepanel is on unless `NODE_ENV=production`. `TRACEPANEL_ENABLED=1` forces
it on, `0` off. The agent starts by itself on the first request.

## Confirm traces

```bash
curl -si http://127.0.0.1:3000/api/catalog/products | grep -i '^tracepanel-'
```

- The response carries `Tracepanel-Id` and `Tracepanel-Url`; the URL opens
  the trace in the console.
- `.tracepanel/` appears in the project root (the store); the agent writes
  the console's address to `.tracepanel/console.addr`.
- An HTML page shows the badge in the corner.
- The MCP `find_traces` tool lists `GET /api/catalog/products`.

Add `.tracepanel/` to `.gitignore`.

## Pitfalls

- `import "@tracepanel/js/register"` at the top of `server.js` is too late in
  an ES module: imports load before code runs, so the HTTP server and the
  driver are already loaded. Use `--import`, `tracepanel run`, or a separate
  entry file that imports `register` and then `await import("./server.js")`.
- Without `app.use(tracepanel())` responses get no trace headers and HTML
  pages no badge.
- Prisma's SQL is recorded through its driver adapter, such as `@prisma/adapter-pg`
  (`new PrismaClient({ adapter: new PrismaPg({ connectionString }) })`).
- A worker, a script or a second service started without `--import` records
  nothing.
- A start script that sets `NODE_ENV=production` turns Tracepanel off.
