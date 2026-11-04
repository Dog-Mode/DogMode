---
name: coding-standards
description: Python style for this codebase — typing, docstrings, imports, logging, error shapes, async discipline.
---

# Coding standards

- Annotate every signature, including `-> None`. **Modern builtins and unions only**: `dict[str, Any]`, `list[str]`, `str | None`. Never `typing.Dict`, `List`, or `Optional`. Do not add `from __future__ import annotations` unless the codebase already uses it or the floor version requires it.
- Where a codebase **mixes legacy typing constructs with modern ones**, prefer modern in new code and **convert only files you are already editing for another reason** — say so in the PR body. Never mass-migrate as a drive-by; it buries the real change in churn.
- Google-style docstrings with `Args:`/`Returns:` on public functions and any non-obvious helper. Module docstring on substantial modules. A short `_private` helper with a one-line docstring — or none — is fine if that matches the surrounding code.
- Imports in three blank-line-separated blocks: stdlib → third-party → first-party package. Absolute imports only; no relative imports.
- `logger = logging.getLogger(__name__)` at module top. **Always `%`-style lazy args** — `logger.info("Rehydrated %s (%d messages)", cid, n)`. Never an f-string or `.format()` inside a logging call. Never `print()` in application source.
- Two error shapes, and no third:
  - **In tools, clients, and utils** — `except Exception as e` → `logger.error(...)`/`logger.warning(...)` → degrade gracefully (`return {"error": ...}`, return `None`, no-op).
  - **At the API boundary** — log the specifics, then raise the framework's error with a **generic** message (`raise HTTPException(status_code=500, detail="Agent error") from e`). The client never sees an exception string or a stack.
- Every `except` logs. Never silently swallow.
- Async by default in an async codebase. Wrap **sync SDK calls** (cloud SDKs, blocking DB drivers, `requests`) in a thread offload such as `asyncio.to_thread` — never call them inline in a coroutine. Reuse module-singleton clients via a `_get_client()` accessor; never construct an HTTP or SDK client per call.
- `_`-prefix module-private functions and constants. In long modules, match whatever section-banner style is already in use (e.g. `# ── Cache ─────`).
- Follow the configured line length if there is one. Otherwise target ~100 chars, hard-wrap before 120, and **do not reflow long lines you are not already touching**.
- Comments explain *why*, never restate *what*.
- Flag on sight, do not fix unasked: modules **imported but not declared** in the manifest, and dependencies **declared but never imported**. Both are real defects; both are somebody's pending decision.
