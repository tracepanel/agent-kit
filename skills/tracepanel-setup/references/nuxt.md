# Nuxt

Signs: `nuxt` in `package.json`; `nuxt.config.ts`; a `server/` directory
with `server/api/` routes (Nitro, h3).

## Install

Pick the package manager by the lockfile (npm, pnpm, yarn, bun):

```bash
npm install @tracepanel/js
```

A regular dependency. Nothing else to install.

## Wire it

Two things: the Nuxt module, and `--import` in `NODE_OPTIONS` so the database
driver is hooked as Nitro loads it (in its worker thread too). A working
setup looks like:

```ts
// nuxt.config.ts
export default defineNuxtConfig({
  // Each request named by its route, the badge on pages, the trace's id on every response.
  modules: ["@tracepanel/js/nuxt"],
});
```

Append to an existing `modules` array; don't replace it.

```json
// package.json
{
  "scripts": {
    "dev": "NODE_OPTIONS=--import=@tracepanel/js/register nuxt dev"
  }
}
```

`NODE_OPTIONS=...` is POSIX shell syntax. For Windows shells, or to keep the
script short, use the CLI, which adds the same flag to `NODE_OPTIONS`:

```json
{ "scripts": { "dev": "tracepanel run nuxt dev" } }
```

## Run

```bash
npm run dev
```

Tracepanel is on unless `NODE_ENV=production`, so it runs in `nuxt dev` and
not in a production build. `TRACEPANEL_ENABLED=1` forces it on.

## Confirm traces

```bash
curl -si http://127.0.0.1:3000/api/catalog/products | grep -i '^tracepanel-'
```

- `Tracepanel-Id` and `Tracepanel-Url` on the response; the URL opens the
  trace in the console. The request is named by its route, such as
  `/api/books/:id`.
- Server-rendered pages show the badge.
- `.tracepanel/` appears in the project root; the console's address is in
  `.tracepanel/console.addr`.
- The MCP `find_traces` tool lists the request, with its SQL.

Add `.tracepanel/` to `.gitignore`.

## Pitfalls

- The module without `NODE_OPTIONS=--import=...`: requests are traced, but
  the `pg`/`mysql2` queries are missing, because the driver loaded before
  Tracepanel.
- Setting `NODE_OPTIONS` replaces any value already there; combine flags in
  one `NODE_OPTIONS` string.
- h3 errors answered with a 500 are recorded as errors; lower statuses are
  responses.
- Prisma's SQL is recorded through its driver adapter on `pg` or `mysql2`.
