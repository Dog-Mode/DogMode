---
name: drawio-diagram
description: Hand-author an editable draw.io (.drawio) diagram as uncompressed mxGraph XML — architecture, agent graph, network topology, sequence flow. Use when the user says "draw a diagram", "make a drawio", "diagram the architecture", or wants an editable visual instead of ASCII.
argument-hint: "<what to diagram> [output path]"
---

# draw.io diagram

**Assume there is no renderer available.** Probe once if it matters — `command -v drawio dot mmdc` — but expect nothing: you hand-write the XML, and the human opens it in the VS Code *Draw.io Integration* extension or drags it into app.diagrams.net. `npx -y @hediet/drawio-cli` might work for export but needs a network fetch and headless Electron — **never depend on it, and never claim you rendered anything you did not.**

Read `references/styles.md` for copy-paste style strings and `references/example-architecture.drawio` for a working file. Start from `references/skeleton.drawio`.

## Hard XML rules

- `compressed="false"` on `<mxfile>` is **mandatory**. The default is a base64+deflate blob — unreadable, un-diffable, un-editable by a later session.
- `mxCell id="0"` (root) and `id="1"` (default layer, `parent="0"`) are reserved. Every real cell has `parent="1"` or a container's id.
- Vertices: `vertex="1"` plus `<mxGeometry x y width height as="geometry"/>`.
- Edges: `edge="1"` plus `<mxGeometry relative="1" as="geometry"/>` plus `source` and `target`.
- Coordinates are absolute in page space — **except children of a container, whose x/y are relative to the container's origin.** This is the number one layout bug.
- Ids must be unique and human-meaningful (`api`, `agent`, `cache`, `durable-store`, `model-provider`) so a later session can edit by id.

## Procedure

1. Confirm the subject and the output path. Default `docs/diagramas/<slug>.drawio`.
2. If the file already exists, **read it and edit in place, preserving existing ids.** Do not regenerate from scratch — that breaks any manual tweak the user made.
3. **Sketch the node list and edge list in plain text and show the user before writing any XML.** Getting the graph wrong is cheap to fix here and expensive to fix in XML.
4. Lay out on a 20px grid: default box 160×60, 80px gutters, left-to-right or top-to-bottom. **Compute every coordinate explicitly** — do not eyeball.
5. Write the file from the skeleton.
6. Validate (step below). Both checks, every time.
7. Tell the user how to open it, and say plainly whether any CLI export is available.
8. Offer to refresh the matching diagram block in the markdown.

## Mandatory validation

Run both, via the repo's package manager if it wraps command execution:

```bash
python -c "import xml.etree.ElementTree as ET,sys;ET.parse(sys.argv[1]);print('xml ok')" docs/diagramas/<f>.drawio
```

Then the dangling-reference check — a `source`/`target` pointing at an id that does not exist is the most common way a hand-written `.drawio` silently renders wrong:

```bash
python - docs/diagramas/<f>.drawio <<'PY'
import sys, xml.etree.ElementTree as ET
cells = ET.parse(sys.argv[1]).iter("mxCell")
cells = list(cells)
ids = {c.get("id") for c in cells}
bad = [(c.get("id"), k, c.get(k)) for c in cells for k in ("source", "target")
       if c.get(k) and c.get(k) not in ids]
print("dangling:", bad or "none")
PY
```

Report both outputs. If `bad` is non-empty, fix it before handing off.

## Repo convention

**Check how the repo already documents diagrams before adding a new format** — grep the docs for fenced ASCII blocks, `mermaid` blocks, and existing `.drawio`/`.svg`/`.png` files.

If the repo's diagrams are ASCII or Mermaid in markdown, **that stays canonical** — it renders on GitHub, in a terminal, and in this transcript. A `.drawio` file is then *additive*:

- Link it from the nearby markdown: `See also: [editable diagram](diagramas/system-overview.drawio)`.
- Keep the in-markdown diagram in sync when you change the XML.
- **Never delete an in-markdown diagram** in favour of a file the user cannot see in a terminal.
- Do not commit exported PNG/SVG unless asked.

Good first targets are whatever the architecture doc already draws in text: a system overview, the agent graph, and the network topology.
