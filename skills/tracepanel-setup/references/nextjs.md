# Next.js

Signs: `next` in `package.json`; `next.config.{ts,js,mjs}`; an `app/`
directory (App Router) or `pages/`.

## Install

Pick the package manager by the lockfile (npm, pnpm, yarn, bun):

```bash
npm install @tracepanel/js
```

A regular dependency. Nothing else to install.

## Wire it

Next.js starts its own server, so there is no `--import` flag: Tracepanel
loads from the instrumentation hook. Three files. A working setup looks like:

```ts
// instrumentation.ts (project root, or src/ when the app uses src/)
export async function register() {
  if (process.env.NEXT_RUNTIME === "nodejs") (await import("@tracepanel/js/next")).register();
}
```

```ts
// next.config.ts
import type { NextConfig } from "next";

const config: NextConfig = {
  // Loaded by Node, not bundled, so its hooks see the drivers as they load.
  serverExternalPackages: ["@tracepanel/js", "ioredis", "bullmq"],
};

export default config;
```

`@tracepanel/js` is required in `serverExternalPackages`. Add `ioredis` and
`bullmq` only when the app uses them; merge into an existing list.

```tsx
// app/layout.tsx
import type { ReactNode } from "react";
import { Tracepanel } from "@tracepanel/js/next/widget";

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <Tracepanel />
      </head>
      <body>{children}</body>
    </html>
  );
}
```

`<Tracepanel />` is the badge and also records the pages in the browser.
Options: `browser={{ service: "shop-web", propagateTo: ["http://127.0.0.1:8000"] }}`
to link calls to another origin; `browser={false}` keeps only the badge.

A BullMQ worker runs outside Next and takes the flag:

```bash
node --import @tracepanel/js/register worker.ts
```

## Run

```bash
npm run dev   # next dev
```

Tracepanel runs in `next dev`. `next start` runs with `NODE_ENV=production`,
where it is off (`TRACEPANEL_ENABLED=1` forces it on).

## Confirm traces

- Open any page: the badge shows in the corner.
- The console is on the app's own origin: `http://localhost:3000/__tracepanel__/`.
- Request an API route, such as `curl http://localhost:3000/api/catalog/products`;
  it shows named by its route, such as `/api/books/[id]`.
- `.tracepanel/` appears in the project root.
- The MCP `find_traces` tool lists the request.

Add `.tracepanel/` to `.gitignore`.

## Pitfalls

- `"@tracepanel/js"` must stay in `serverExternalPackages`: bundled by Next,
  it does not load as Node's own module and cannot hook the server.
- `ioredis`/`bullmq` bundled by Next are not seen; list them in
  `serverExternalPackages` too.
- Only the Node.js runtime is traced; Edge routes and middleware on the
  Edge runtime are not.
- Requests to `/__tracepanel__/` are not traces of the app, and the console
  answers this machine only, even with `next dev -H 0.0.0.0`.
- `<Tracepanel />` belongs in the root layout's `<head>`, so its recording
  runs before the app's scripts. A script loaded before it should look up
  `fetch` on each call, or its calls are not recorded.
- The worker or any script outside `next dev` records nothing without
  `--import`.
