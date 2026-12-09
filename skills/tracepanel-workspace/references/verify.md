# One request, one tree across the services

## Start the services

Start each service as its stack's reference says, in the background, each on
a free port, and point each at the services it calls on those ports (the
variable or config found in step 1). Leave a service the user already runs
alone: use it. Every service on the host starts in the environment that names
the shared store; a service in Docker needs the agent on the host first
([docker.md](docker.md)).

## Send one request through the chain

Pick the endpoint of the first service whose handler calls the next one (a
GraphQL BFF's query whose resolvers call a REST API; a gateway's route).
Send it once and keep its trace id, from the `Tracepanel-Id` response header:

```bash
curl -s -D - -o /dev/null http://127.0.0.1:PORT/path | grep -i '^tracepanel-'
```

A response with no `Tracepanel-Id` (a server the SDK has no middleware for,
such as Apollo Server's standalone one) still records: find the trace with
`find_traces` or the console's list instead.

## Read the trace

With the MCP tools in this session: `get_trace` with the id. Its answer has
a line on the chain, how many traces the request reached in the other
services and which services:
`chain: 3 traces down its calls (orders, payments)`. `list_calls` with
`trace` and the id lists the calls of the whole chain by app, such as each
service's SQL, and `search_logs` with `trace` their log records.
`find_traces` with `service:<name>` lists each service's traces.

Without them (the coding agent must reload its MCP servers first), ask the
agent's console, at the address in `<workspace>/.tracepanel/console.addr`:

```bash
CONSOLE=$(cat .tracepanel/console.addr)
curl -s "${CONSOLE}api/traces/TRACE_ID/chain"   # the trace and every trace down its calls
curl -s "${CONSOLE}api/services"                # every service, with the ones it calls
```

The chain's `traces` hold one entry per trace, the first one's and then each
trace a call reached, with the trace above it and the span that called. One
entry per service in the path means the chain is whole.

## When a service's trace is missing

- It isn't listed at all: it went to another store. Look for a
  `.tracepanel/` inside its repo with a fresh `agent.addr`: the setting
  didn't reach the process ([shared-store.md](shared-store.md)).
- It is listed but not under the call: the call carried no W3C
  `traceparent`. The caller's HTTP client must be one the SDK records (the
  stack's reference lists them), and a proxy between the two must pass the
  header on.
- The service is in Docker: [docker.md](docker.md).

Stop the processes and containers you started, unless the user wants them
running. An agent an SDK started exits by itself after 30 minutes unused.
