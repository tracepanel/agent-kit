# Bun

Signs: `bun.lock` (or `bun.lockb`), `bunfig.toml`, `@types/bun`; a server
entry that calls `Bun.serve(...)`, or Hono/Elysia run by `bun`.

## Install

```bash
bun add @tracepanel/js
```

A regular dependency. Nothing else to install.

## Wire it

Two things: preload `@tracepanel/js/register`, and serve through
`serve()` from `@tracepanel/js/bun`, which is `Bun.serve` with each route
traced under its pattern. A working setup looks like:

```ts
// server.ts
import { serve } from "@tracepanel/js/bun";

serve({
  port: 3000,
  hostname: "127.0.0.1",
  routes: {
    "/api/catalog/products": { GET: listProducts },
    "/api/catalog/products/:slug": { GET: getProduct },
    "/api/cart/items": { POST: addToCart },
  },
  fetch: () => new Response("Not Found", { status: 404 }),
  error: (error) => {
    console.error(error);
    return new Response("Internal Server Error", { status: 500 });
  },
});
```

Replace `Bun.serve(` with `serve(` from `@tracepanel/js/bun`; the options stay
the same.

```json
// package.json
{ "scripts": { "dev": "bun --preload @tracepanel/js/register server.ts" } }
```

Hono on Bun: add its middleware and serve `app.fetch`:

```ts
import { Hono } from "hono";
import { serve } from "@tracepanel/js/bun";
import { tracepanel } from "@tracepanel/js/hono";

const app = new Hono();
app.use(tracepanel());
serve({ fetch: app.fetch });
```

Any other fetch handler, such as Elysia's `handle`, is wrapped with
`withTracepanel()` from `@tracepanel/js/bun`.

SQL is recorded from `pg`, `mysql2`, `better-sqlite3`, `node:sqlite` and
`libsql`. Drizzle on `drizzle-orm/node-postgres` with a `pg` pool works as
is:

```ts
// lib/db.ts
import { drizzle } from "drizzle-orm/node-postgres";
import pg from "pg";
import * as schema from "./schema.ts";

export const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
export const db = drizzle({ client: pool, schema });
```

## Run

```bash
bun run dev   # bun --preload @tracepanel/js/register server.ts
```

Tracepanel is on unless `NODE_ENV=production`; `TRACEPANEL_ENABLED=1` forces
it on. The agent starts by itself on the first request.

## Confirm traces

```bash
curl -si http://127.0.0.1:3000/api/catalog/products | grep -i '^tracepanel-'
```

- `Tracepanel-Id` and `Tracepanel-Url` on the response; the request is named
  by its route pattern, such as `/api/catalog/products/:slug`.
- `.tracepanel/` appears in the project root; the console's address is in
  `.tracepanel/console.addr`.
- The MCP `find_traces` tool lists the request with its SQL.

Add `.tracepanel/` to `.gitignore`.

## Pitfalls

- Plain `Bun.serve` without `serve()`/`withTracepanel()`: no request traces.
- Without `--preload` the drivers load before Tracepanel and their queries
  are missing.
- Bun's own database clients (`Bun.sql`, `bun:sqlite`) are not among the
  recorded drivers; use `pg`, `mysql2`, `better-sqlite3` or `libsql`.
- Bun has no CPU profiles and no local variables in error frames.
