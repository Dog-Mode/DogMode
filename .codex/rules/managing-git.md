---
name: managing-git
description: Branching, commit message, and PR conventions — read the repo's own history and match it.
---

# Managing git

- **Never commit to the default branch.** Branch first, always. Confirm the default with `git branch --show-current` and `git symbolic-ref refs/remotes/origin/HEAD`.
- **Match the repo's existing conventions instead of importing your own.** Before the first commit of a session, read `git log --oneline -30` and `git branch -a`, and follow what you find:
  - **Branch naming** — copy the dominant prefix and separator style (`feat/`+`_`, `feature/`+`-`, ticket ids, or no prefix). If several styles coexist, use the most recent dominant one and do not invent a new one.
  - **Commit subjects** — copy the dominant style: casing, imperative vs gerund, typical length, whether a type prefix or scope is used. **If the history uses Conventional Commits, use them. If it does not, do not introduce them.** Same for emoji: match, never introduce.
  - **History shape** — if the history is squash/merge commits from PRs, do not rewrite it; if the project rebases, follow that.
- **Work on a branch in the current checkout** — feature, bug fix, doc or rule edit, dependency bump. Start a new task with `git switch -c feat/<slug> origin/<default> --no-track` after fetching the remote; continue the current feature branch for an existing task. Inspect and preserve uncommitted work before switching. Keep edits visible in the user's working directory. Use a worktree only when the user explicitly requests one.
- **If a worktree was requested**, create it as a sibling checkout at the workspace root, beside the primary repository: `../<repo>-<slug>` when running from the primary repository root. Never create it inside the repository or in a `worktrees/` folder. It is a linked checkout of the same repository, not a new remote repo.
- **Remove completed worktrees.** Once the task is finished and its changes are merged, verify the checkout is clean (including untracked and ignored files), then run `git worktree remove <path>` from outside it. Never force removal or discard uncommitted or unpushed work; report any obstacle to cleanup. Remote branch deletion stays a user action.
- Whatever the style, a subject must say *what changed*. **Banned in every repo: a bare `fix`, `update`, `changes`, `wip`.** Add a body only when it carries information the subject cannot.
- One logical change per commit. Never mix a refactor with a behaviour change.
- **Commit as work progresses.** The user authorizes small, coherent checkpoint commits during ongoing work. Commit each verified slice instead of accumulating unrelated changes until the task ends. Keep the code and the tests needed for that checkpoint together; explain generated lockfile churn separately. A checkpoint commit does not mean the task is Done or ready for a PR.
- **Never `git add -A`.** Stage explicit paths, and show `git status --short` before staging.
- Forbidden: `git commit --no-verify`, `git reset --hard`, `git clean -fd`, and amending anything already pushed.
- **Never commit a file from these categories**, whether or not it happens to be gitignored: env files (`.env*`, except a committed example), infrastructure variable files (`*.tfvars`, `*.tfvars.json`, except an example), cloud or service credential files (keys, service-account JSON, `*.pem`), local editor/agent settings overrides, and log or generated-data directories. If one is staged or present in a diff, **refuse and say which file** rather than committing around it.
- **Checkpoint commits are authorized by the standing instruction above. Push only when the user asks**, except after a rebase (next rule). PR and merge authorization remain separate, and the completion gate in `pipeline.md` still applies.
- **After every rebase, push — always, whatever the rebase was** (onto `origin/main`, interactive, `--continue`, `--autosquash`, or conflict resolution) and whether or not the branch was pushed before. A rebased branch left local-only silently diverges from the remote and the PR. Push with `git push --force-with-lease` (plain `--force` is forbidden), or `git push -u origin <branch>` if the branch has no upstream. If the push is rejected or fails, report it; never leave the rebase "done" with the push skipped. A rebase you abort (`--abort`) rewrote nothing and needs no push.
- Open PRs against the default branch, following whatever merge strategy the history shows. Before opening one, satisfy the Kanban lifecycle and completion gate in `pipeline.md`; an unfinished task cannot produce a partial or draft PR except under the explicit task-specific exception recorded there.
- End commit messages with a `Co-Authored-By:` trailer naming the model running the session (e.g. `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`), never a fixed model. End PR bodies with the generated-with line.

## Submodules — one per microservice

The parent repo holds no microservice code: each microservice is its own repo, mounted here as a git submodule. Commands live in the `managing-git` skill, "Submodules".

- **Submodules are for microservices only.** A shared tool that is not a running service (a data-prep script such as `etl/`, a loader, a one-off job) lives directly in the parent repo in its own top-level folder, with its own `AGENTS.md`, and changes through ordinary PRs.

- **One service = one repo = one submodule** at `services/<service>/`. `<service>` is kebab-case and equals the repo name under the `Dog-Mode` org. Add it with a **relative URL** (`../<service>.git`) and `-b main`, so `.gitmodules` works over HTTPS and SSH alike.
- **Service first, parent second.** Commit, push and merge inside the service repo, then bump the gitlink in the parent. The parent only ever points at a commit already on the service's `origin/main`, never at an unpushed or unmerged one.
- **Never commit in a submodule's detached HEAD.** Before the first edit, cut `feat/<slug>` from the service's `origin/main`, using the same `<slug>` as the parent branch.
- `git worktree add` does not populate submodules: run `git submodule update --init --recursive` in every new worktree.
- Stage a bump as `git add services/<service>` (the gitlink), never as files inside it. A new submodule's `.gitmodules` entry and gitlink go in the same commit.
- A change spanning several services lands as **one** parent commit bumping every affected pointer; that commit is the integration point.
- **Stop and ask** before creating a service repo (`gh repo create`) or removing a submodule. For removal, print the commands and let the user run them.
