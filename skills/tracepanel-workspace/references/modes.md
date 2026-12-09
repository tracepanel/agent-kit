# One agent for all, or one per repo

Either way, a call from one service to another carries the W3C trace
context, and the trace of the service it reached links under the call: in any
language, with a Tracepanel SDK or OpenTelemetry.

## One shared agent and store

Every service names the same store ([shared-store.md](shared-store.md)), so
they all send to one agent.

- One console for all: a request's call tree goes from app to app, each
  trace under the call that made it, with its app's name. The sidebar's app
  switcher (and `service:` in a search) narrows to one app.
- The Services page draws an arrow from app to app.
- The MCP server reads that one store, so `get_trace`, `list_calls`,
  `search_logs` and `get_profile` follow a request down the whole chain:
  "the traces down its chain of calls" in their answers.
- One OTLP port (`127.0.0.1:4318`) for the services that export with
  OpenTelemetry.
- One store keeps the newest 2000 traces of all the services together
  (`max_traces`, `TRACEPANEL_MAX_TRACES` raises it).

## An agent per repo

Each repo keeps its own `.tracepanel/`, agent and console: the default, as
tracepanel-setup leaves it.

- Each agent lists itself in the user's cache directory. A call to a service
  of another repo links to that trace in the other repo's console, and a
  console asks the other agents for the traces it doesn't hold.
- The Services page has no arrows between repos.
- A repo's MCP server asks the other agents too, as the console does: its
  `get_trace`, `list_calls`, `search_logs` and `get_profile` follow a request
  into the other repos, and on from those into the next ones, with links to
  their consoles. It reaches only the agents that run: a repo whose services
  aren't started has no agent to ask. An agent that doesn't answer in time is
  named in the answer as one that didn't answer (not as "not traced"), and
  its traces are left out.
- Only one agent holds an OTLP port. The first to start takes
  `127.0.0.1:4318`; give each other repo `TRACEPANEL_OTLP=127.0.0.1:4319`
  (4320, ...) or `TRACEPANEL_OTLP=off`, in the environment its services start
  in. The console's sidebar says who holds the port when it's taken.

Pick it for repos that don't call each other, or that are worked on and
started apart.
