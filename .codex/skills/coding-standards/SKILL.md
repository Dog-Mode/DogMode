---
name: coding-standards
description: Audit source files against this repo's written conventions — lazy logging, modern typing, error shapes, async discipline. Use when the user says "check coding standards", "audit style", "does this follow our conventions", or before opening a PR.
argument-hint: "[path | --fix]  (default: the staged + unstaged diff)"
---

# Coding standards audit

Applies `.claude/rules/coding-standards.md`. **Do not restate the rule** — read it, then check against it.

For files under `services/<service>/`, the yardstick is that service's `AGENTS.md` "Conventions" section, not the Python defaults. Audit each service in a diff against its own conventions, and report per service. The greps in step 2 and the rewrites in step 4 encode the **defaults**: before running them on a service, drop every check its conventions override, and add checks for what its conventions require. Where the service is silent, use the precedence in `coding-standards.md`.

Not the same as the built-in `/simplify`: that one chases reuse and efficiency and edits code. This one checks conformance to *this repo's written conventions* and **reports before touching anything**.

**Check for a linter/formatter config first** (`ruff.toml`, `[tool.ruff]`, `.pre-commit-config.yaml`, `eslint.config.*`, `biome.json`). If the repo has one, run it first and use this skill for what it cannot check — error shapes, async discipline, docstrings, why-not-what comments. If the repo has none, this skill is the substitute. Either way, **never propose installing a linter, formatter, or type checker** — that decision belongs to the maintainer.

## 1. Pick the target

- Argument given ⇒ that path (file or directory).
- No argument ⇒ `git diff --name-only HEAD` filtered to the repo's source extensions; if that is empty, `git diff --name-only --cached`. If still empty, say so and ask for a path.

## 2. Run the greps

Run the set matching the language, over the target, and **read each hit in context before reporting it**.

**Python:**

```bash
grep -rn 'logger\.\w*(f"' <target>                      # f-string in a logging call
grep -rn '\.format(' <target> | grep -i 'logger\|log\.' # .format() in a logging call
grep -rn 'from typing import' <target>                  # then check for Dict/List/Optional/Tuple
grep -rn 'Dict\[\|List\[\|Optional\[\|Tuple\[' <target>
grep -rn 'print(' <target>                              # never in application source
grep -rn -A1 'except' <target> | grep -n 'pass'         # silent swallow
grep -rn 'detail=str(e)\|detail=f"' <target>            # exception text leaked to the client
grep -rn '\.client(\|\.resource(\|requests\.' <target>  # sync SDK — check it is behind a thread offload
grep -rn 'AsyncClient(\|ClientSession(' <target>        # per-call client instead of a _get_client() singleton
grep -rn 'from \.' <target>                             # relative import
```

**TypeScript / JavaScript:**

```bash
grep -rn 'console\.\(log\|debug\)' <target>             # debug logging left in
grep -rn ': any\|as any\|<any>' <target>                # widened type
grep -rn '![.)]' <target>                               # non-null assertion
grep -rn 'catch' -A1 <target> | grep -n '}'             # empty catch block
grep -rn 'fetch(' <target>                              # network call outside the services layer
grep -rn 'JSON.parse(' <target>                         # unguarded parse of persisted/untrusted data
```

Also read for what grep cannot see: missing return annotations, `-> None` omitted, docstrings missing `Args:`/`Returns:` on public functions, import blocks out of order, a **hardcoded model id / region / endpoint / resource id**, and a comment restating *what* instead of *why*.

## 3. Report

One table, most severe first:

| `file:line` | rule | severity | fix |
|---|---|---|---|

Severity: **Blocker** (leaks an exception to a client, swallows an error silently, blocks the event loop) / **Should fix** (f-string logging, legacy typing in a file you are already editing, missing annotation) / **Nit** (docstring, import order, banner). Cap nits at five.

If a file is clean, say it is clean. Do not manufacture findings.

## 4. `--fix`

Only with `--fix`, and only these **unambiguous mechanical** conversions, and only in a service whose conventions call for the target form (explicitly, or through the Python-defaults fallback in `coding-standards.md`). **Never rewrite code toward a default its service's conventions override**; report the item instead:

- `logger.x(f"… {a} …")` → `logger.x("… %s …", a)`
- `Optional[X]` → `X | None`, `Dict[K, V]` → `dict[K, V]`, `List[X]` → `list[X]`, `Tuple[...]` → `tuple[...]`, pruning the now-unused `typing` import
- a relative import → the absolute first-party path

Everything else stays a report item — error-shape changes, async restructuring, and docstrings are judgement calls.

Scope discipline: fix only within the requested target. **No drive-by mass migration** of legacy typing in files that are not the explicit target.

Then verify with the cheapest syntax check the language offers, and show the output — e.g. the interpreter's compile-only mode for Python (`python -m py_compile <files>`, via the repo's package manager) or the project's type-check script for TS.

Finish with the list of files changed, the count of fixes per category, and the remaining report items. Do not commit.
