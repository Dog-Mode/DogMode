---
name: general
description: Baseline working agreements — toolchain discovery, dependency hygiene, env vars, secrets, and which docs to distrust.
---

# General

## Discover the toolchain, do not assume it

Every service has its own toolchain. For work on a service, run all discovery below **inside `services/<service>/`**, and never reuse another service's answer. The same goes for a shared tool's own folder (e.g. `etl/`). For parent-repo work (the harness, docs, submodule bumps, worktree pruning), run it at the repo root, where the parent's own entry points live.

- **Runtime version** comes from the repo, not from habit: `.python-version`, `.nvmrc`, `.tool-versions`, `requires-python` in `pyproject.toml`, or `engines` in `package.json`. If the declared floor is lower than the pinned version, do not write syntax that breaks on the floor.
- **Package manager** comes from the lockfile: `uv.lock` → uv · `poetry.lock` → poetry · `pdm.lock` → pdm · `Pipfile.lock` → pipenv · bare `requirements.txt` → pip · `package-lock.json` → npm · `pnpm-lock.yaml` → pnpm · `yarn.lock` → yarn · `bun.lockb` → bun. **Use that one exclusively and never mix two.** Do not hand-activate a virtualenv when the manager wraps command execution for you.
- Respect the manifest's existing **pinning convention** (exact pins vs ranges, and any runtime/dev split). Say out loud when a lockfile will change.
- **Prefer declared entry points** — `Makefile`, `justfile`, `Taskfile`, `package.json` scripts — over raw commands, so drift stays in one file. Read the runner before inventing a command.

## Do not assume tooling exists

- **Check for a linter, formatter, and type-checker config before assuming one** (`ruff.toml`, `.ruff.toml`, `[tool.ruff]`, `.eslintrc*`, `eslint.config.*`, `biome.json`, `.pre-commit-config.yaml`, `mypy.ini`, `[tool.mypy]`, `tsconfig.json`). If none exists, do not run one, do not claim one passed, and **do not add one without asking.** Style then comes from `coding-standards.md` and from reading neighbouring code.
- **Check which test directories actually contain tests.** Empty scaffolding directories are common. Never claim "tests pass" when nothing ran, and name the suite you actually ran.

## Configuration and secrets

- Never invent an env var. Every one must exist in the settings module and the example env file. A new one also needs its row in the project docs, and the deploy pipeline's env injection if the running container reads it.
- **Secrets never enter source, infrastructure variable files, logs, or the transcript.** Never echo a secret value, not even to confirm it is set.
- Do not read the real env file or infrastructure secret variable files (`.env`, `*.tfvars`, credential files). Do not run infrastructure `apply` or `destroy` locally — those go through the deploy pipeline.

## Conventions

- If the project has a **user-facing language** different from its code language, keep them separate: user-visible strings in the product language, and identifiers, comments, docstrings, commit messages, and docs in the code language. Find which is which before writing copy.
- Treat roadmap and TODO markdown as **stale until verified against the code.** These files routinely contradict the repo and sometimes themselves; check before acting on them.
