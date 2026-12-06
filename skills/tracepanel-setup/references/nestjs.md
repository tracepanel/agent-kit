# NestJS

Signs: `@nestjs/core` and `@nestjs/platform-express` in `package.json`;
`src/main.ts` with `NestFactory.create(AppModule)`; `nest-cli.json`.

## Install

Pick the package manager by the lockfile (npm, pnpm, yarn):

```bash
npm install @tracepanel/js
```

A regular dependency. Nothing else to install.

## Wire it

Nest runs on Express: load `@tracepanel/js/register` before the compiled app
and add the Express middleware in `main.ts`. A working setup looks like:

```ts
// src/main.ts
import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import type { NestExpressApplication } from "@nestjs/platform-express";
import { tracepanel } from "@tracepanel/js/express";
import { AppModule } from "./app.module.js";

const app = await NestFactory.create<NestExpressApplication>(AppModule);
// The badge on HTML pages (Swagger UI), the trace's headers on every response.
app.use(tracepanel());
await app.listen(3000);
```

```json
// package.json
{
  "scripts": {
    "build": "tsc -p tsconfig.json",
    "dev": "node --enable-source-maps --import @tracepanel/js/register dist/main.js"
  }
}
```

Prisma records its SQL on a driver adapter:

```ts
// src/database.module.ts
import { PrismaPg } from "@prisma/adapter-pg";
import { PrismaClient } from "./generated/prisma/client.js";

export class PrismaService extends PrismaClient {
  constructor() {
    super({ adapter: new PrismaPg({ connectionString: DATABASE_URL }) });
  }
}
```

TypeORM, Mongoose and `ioredis` need no code. A BullMQ
worker in its own process needs the same `--import`.

Tests on Vitest can take the plugin (optional):

```ts
// vitest.config.ts
import { defineConfig } from "vitest/config";
import { tracepanel } from "@tracepanel/js/vitest";

export default defineConfig({ plugins: [tracepanel()] });
```

## Run

```bash
npm run build && npm run dev
```

With `nest start --watch`, use the CLI, which puts the flag in
`NODE_OPTIONS` for the processes it starts:

```json
{ "scripts": { "start:dev": "tracepanel run nest start --watch" } }
```

Tracepanel is on unless `NODE_ENV=production`; `TRACEPANEL_ENABLED=1` forces
it on.

## Confirm traces

```bash
curl -si http://127.0.0.1:3000/api/catalog/products | grep -i '^tracepanel-'
```

- `Tracepanel-Id` and `Tracepanel-Url` on the response; the URL opens the
  trace. The handler shows as the controller method, such as
  `CatalogController.listProducts`.
- `.tracepanel/` in the project root, the console's address in
  `.tracepanel/console.addr`. Swagger UI pages show the badge.
- The MCP `find_traces` tool lists the request.

Add `.tracepanel/` to `.gitignore`.

## Pitfalls

- Only Nest on Express (`@nestjs/platform-express`) is supported; the
  middleware is `@tracepanel/js/express`.
- `import "@tracepanel/js/register"` at the top of `main.ts` is too late;
  the flag or `tracepanel run` must load it.
- Prisma's SQL is recorded through its driver adapter on `pg` or `mysql2`,
  such as `@prisma/adapter-pg`.
- An `HttpException` below 500 is a response, not an error: expect no issue
  for a 404 or 422.
