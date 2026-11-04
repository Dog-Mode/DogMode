---
name: frontend
description: Web frontend standards (React / TypeScript), the streaming client contract, and auth/session handling. Read before editing UI code or the API contract doc.
paths: ["frontend/**", "web/**", "ui/**", "client/**", "src/**/*.ts", "src/**/*.tsx", "docs/*api*.md", "services/*/frontend/**", "services/*/web/**", "services/*/ui/**", "services/*/client/**", "services/*/src/**/*.ts", "services/*/src/**/*.tsx", "services/*/docs/*api*.md"]
---

# Frontend

**Detect the stack before assuming it.** Read `package.json` (framework, bundler, TypeScript, styling, lint stack and their major versions), the lock file, the `scripts` block, and any `.tool-versions`/`.nvmrc`. If the repo has **no** JS/TS frontend yet, do not scaffold one unasked — and if an unmerged branch already holds one, ask whether that is the base before writing a second.

## Commands

- Use the declared scripts / task-runner targets, not raw `vite`/`tsc` invocations. Check whether the build runs type-checking (`tsc -b && vite build`) — if it does, a type error is a build failure, and that build is your verification command.

## TypeScript

- **Read `tsconfig.json` rather than guessing its strictness.** The three that most change how you write code: `verbatimModuleSyntax` (⇒ `import type { X } from '...'` for type-only imports), `noUnusedLocals`/`noUnusedParameters` (⇒ no dead code, no unused params), `erasableSyntaxOnly` (⇒ no enums, no parameter properties).
- Types live in a dedicated types directory. **Match the existing export idiom** — a codebase that exports at file bottom keeps doing that; do not mix in inline `export` declarations.
- Props interfaces named `<Thing>Props`.
- **Never `any`.** Prefer a narrow union (`role: 'user' | 'assistant'`) over a widened `string`.

## Components and structure

- Match the established component export style (default vs named) instead of introducing a second one.
- **Network access only through the services layer.** Never `fetch` from a component.
- **One auth provider, one session shape.** Anything read back from `localStorage`/`sessionStorage` goes through a guarded parse — **never `JSON.parse` a persisted session unchecked**, since a stale or tampered value crashes the app at boot.
- **Read a token out of the URL, copy it into state, then clear the query string immediately** so it does not linger in history, logs, or a shared link.
- Match the existing styling approach (utility classes vs modules vs CSS-in-JS) and the existing palette. Absent a formatter config, match the surrounding indentation, quote style, semicolons, and trailing commas.
- Do not add a router, a state-management library, or new node dependencies unasked.

## The contract

- **The API contract doc is the source of truth**, not your reading of the handler. Any change to endpoints, streaming event types, error shapes, CORS, or the auth flow updates it in the same change.
- **The streaming client must parse every event type the server emits**, handle the terminal sentinel, and handle a mid-stream disconnect without leaving the UI stuck in a pending state. Test the cache-hit path too, where the whole reply may arrive as a single event.
- Send the auth header on every authenticated request. **Never hardcode an API base URL** — read it from the build-time env.
- CORS origins come from configuration. **Never widen to `*` outside local dev.**
- If a secondary or reference client exists (a fallback UI, an example script), it consumes the same contract — **keep it working** and update it in the same change.
- Keep user-facing copy in the project's product language; identifiers, comments, and docs in the code language.
