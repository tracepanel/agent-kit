---
description: Write the Tracepanel before/after report of the change for the PR or the chat
argument-hint: "[title, e.g. Fix N+1 in the product list]"
disable-model-invocation: true
---

Write the runtime report of the change in this working tree with the
`tracepanel` MCP tools. Title: $ARGUMENTS

Before anything else: this needs the `tracepanel` MCP tools. If they aren't
available, run the `tracepanel-setup` skill (or just the SDK's
`mcp install` when Tracepanel is already in the app), ask the user to reload
the MCP servers with `/mcp`, and stop until they are there.

1. Find the endpoint the change is about (`git diff`, then `find_traces`
   with its route). Take the newest trace before the change as "before" and
   the newest after it as "after"; when there is no after trace yet,
   `request` the endpoint first. Ask the user when the pair isn't clear.
2. `check` the after trace. A FAIL goes at the top of what you show.
3. `report` with the two trace ids and the title (without one, a short
   title from the change: "Fix N+1 in the product list").
4. Show the report's Markdown as it is, then name the files it wrote under
   `.tracepanel/reports/`: the snapshot HTML files open in any browser and
   are meant to be attached to the PR. If a PR exists or is being opened,
   offer to put the Markdown in its description.
