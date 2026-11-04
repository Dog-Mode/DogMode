# Wiring a Miro MCP server

Check for an existing `.mcp.json` at the repo root first and add to it rather than replacing it. If there is none, pick one transport, create the file, then run `/mcp` to connect (restart the session if tools still do not appear).

## Option A — official remote server (recommended)

No token in a file; auth happens interactively in the browser via `/mcp`.

```json
{
  "mcpServers": {
    "miro": {
      "type": "http",
      "url": "https://mcp.miro.com/"
    }
  }
}
```

Then `/mcp` → select `miro` → **Authenticate**. Grant at least `boards:read` and `boards:write`.

## Option B — local stdio server

For a community npm server that takes a token. Use `${MIRO_OAUTH_TOKEN}` interpolation so the value lives in your shell environment, **never in the file**.

```json
{
  "mcpServers": {
    "miro": {
      "command": "npx",
      "args": ["-y", "<miro-mcp-package>"],
      "env": { "MIRO_OAUTH_TOKEN": "${MIRO_OAUTH_TOKEN}" }
    }
  }
}
```

Export the token in your shell profile (not in `.env`, not in the repo):

```bash
export MIRO_OAUTH_TOKEN=...   # from https://miro.com/app-settings/user-profile/apps
```

## Scopes

`boards:read` `boards:write`. Item-level operations need both.

## Verifying

`/mcp` should list `miro` as connected, and `mcp__miro__*` tools should appear in the session's tool list. Tool names and parameter shapes **differ between servers** — enumerate them and read one existing board item before bulk-creating.

## Do not

- Commit `.mcp.json` with a literal token in it. If you use Option B, `.mcp.json` is safe to commit only because the token is an env reference.
- Paste a token into a shell command (it lands in history and in the transcript).
- Put secrets, cloud resource identifiers, account ids, or real network/subnet ids on a board — it is a shared external surface.

## Fallback

Until this is wired, use the `drawio-diagram` skill. It needs no network and produces a file that lives in the repo.
