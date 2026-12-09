---
name: tracepanel-workspace
description: Sets Tracepanel up in several repositories at once, run from the folder that holds them, such as five services that call each other. Finds the service repos and their stacks, picks one shared agent and store for all (one console, the Services map with its arrows, the MCP server sees whole chains of calls) or an agent per repo, sets each repo up as tracepanel-setup does, points every SDK at the shared store, writes the MCP configs, handles apps in Docker that reach the agent on the host, and confirms one request shows one tree across the services. Use when the user asks to set up Tracepanel in all services, repos or projects of a folder or workspace.
---

# Set up Tracepanel in several repositories

Goal: every service in the folder records its traces, and a request that goes
through several of them reads as one trace, its call tree going from app to
app, in the console and through the `tracepanel` MCP server. Do the steps in
order and stop at the first one that fails, saying why.

The folder you were started in is the workspace: it holds the repositories.
The shared store is `.tracepanel/` in it.

## 1. Find the services

List the workspace's direct subfolders (and one level deeper for a monorepo
with `apps/` or `services/`). A service is a folder with a stack's signs: read
the table in step 1 of [tracepanel-setup](../tracepanel-setup/SKILL.md) and
its reference for each stack found. Skip libraries, docs and infrastructure
repos. For each service note:

- its stack and SDK (Python, JavaScript, Go, Java), and its package manager;
- how it starts and on which port, and how it finds the services it calls
  (an environment variable such as `SERVICE_URL`, a config file);
- whether it runs on the host or in Docker (`compose.yaml`,
  `docker-compose.yml`, a `Dockerfile` the dev setup uses).

Show the user the list: service, stack, port, what it calls.

## 2. Pick the mode

| Mode | Pick it when |
| --- | --- |
| One shared agent and store (the default) | The services call each other. One console lists them all, the Services page draws an arrow from app to app, and the MCP server follows a request down the whole chain. |
| An agent per repo | The repos are unrelated, or each team works on its own. Each repo keeps its own `.tracepanel/` and console; a call to another repo links to that repo's console, and a repo's MCP server follows the chain through the other repos' running agents. |

Pick the shared mode when the services call each other and the user didn't
say otherwise. Ask only when it's unclear whether they belong together.
[modes.md](references/modes.md) says what each mode gives and costs.

## 3. Set up each repo

For each service, do steps 2 and 4 of
[tracepanel-setup](../tracepanel-setup/SKILL.md): install the SDK as the
stack's reference says, the **same Tracepanel version in every repo** (Java
is still at 0.16: see the note in
[shared-store.md](references/shared-store.md)), wire it, add `.tracepanel/` to the repo's `.gitignore`. Then, in the shared mode,
point it at the shared store with the setting
[shared-store.md](references/shared-store.md) gives for its SDK, and give it a
`service` name if its default isn't clear. Add `.tracepanel/` to the
workspace's `.gitignore` too when the workspace is a repository itself.

In the per-repo mode, give each repo's agent its own OTLP port, or `off`
(see [modes.md](references/modes.md)).

A service in Docker: [docker.md](references/docker.md).

## 4. Connect the MCP server

Write the server into each repo's config, on the shared store, and into the
workspace root's when the user runs the coding agent there:
[mcp.md](references/mcp.md). In the per-repo mode, step 3 of
tracepanel-setup as it is.

## 5. Confirm one tree across the services

[verify.md](references/verify.md): start the services, send one request
through the chain, and read its trace: the call into the next service holds
that service's trace, with its own spans and its app's name. Stop the
processes and containers you started.

## 6. Tell the user

A short table: service, stack, what changed (files), how to start it. Then
the shared store's path, how to open the console, how to start the agent on
the host when a service runs in Docker, which MCP configs were written and
whether the coding agent must reload its MCP servers (`/mcp` in Claude Code),
and the trace that showed the chain, with its link.
