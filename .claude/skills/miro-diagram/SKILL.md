---
name: miro-diagram
description: Build or update a diagram on a Miro board through the Miro MCP server — architecture maps, flows, planning boards. Use when the user says "put this on Miro", "make a Miro board", "update the Miro diagram", or names a board.
argument-hint: "<what to diagram> [board id or url]"
---

# Miro diagram

Requires a **Miro MCP server** connected to this session. `references/mcp-setup.md` has both transports.

## Phase 0 — wiring gate

Check whether Miro tools are actually available in this session (look for `mcp__miro__*` or similarly-prefixed tools), and whether the repo has an `.mcp.json` at all.

**If the tools are not there: stop.** Point the user at `references/mcp-setup.md`, tell them `.mcp.json` must exist and the session be reconnected (`/mcp`), and offer `drawio-diagram` as the fallback that works right now. **Do not describe a board you did not create, and do not invent tool calls.**

## Phase 1 — discover, do not assume

Tool names differ between the official remote server and the community npm servers, and this skill cannot verify them ahead of time.

1. Enumerate the available Miro tools and their parameters from the session's tool list.
2. Before bulk-creating, **read one existing item** on the target board to learn the real argument shape (geometry units, style keys, how position is expressed).
3. Adapt to what the server exposes. If it has a native connector tool, use it; if not, fall back to shapes with text and skip connectors rather than guessing an endpoint format.

## Phase 2 — build

1. **Plan on paper first** and show the user: one frame per subsystem, the node list, the connector list. Cheap to correct here.
2. Resolve the board: prefer **updating an existing board by id** over creating another one. Ask if ambiguous — duplicate boards are the usual failure mode.
3. Create top-down: board → frames → shapes → connectors → standalone text.
4. Use a **fixed grid: 200px horizontal, 120px vertical**, origin at the frame's top-left. Deterministic coordinates make the board re-runnable and diffable across sessions; hand-placed items are not.
5. Batch where the server supports it; otherwise create sequentially and stop on the first error rather than continuing to half-build.

## Phase 3 — hand off

Print:

- the board URL,
- the **id → label map** for every item created, so a later session can edit instead of duplicating,
- what you skipped and why.

## Rules

- Never paste a Miro OAuth token into a command, a file in the repo, or this transcript.
- Miro is for shared/collaborative diagrams. For a diagram that belongs **in the repo**, use `drawio-diagram` — a `.drawio` file is versioned and reviewable, a board is not.
- Board content is external and shared. Do not put secrets, cloud resource identifiers, account ids, or real network/subnet ids on a board.
- Creating a board publishes content to a third-party service. Confirm before the first create call if the user has not already asked for it explicitly.
