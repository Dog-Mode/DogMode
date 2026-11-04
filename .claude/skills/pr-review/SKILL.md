---
name: pr-review
description: Review a PR, a branch, or the working diff against this repo's checklist and contracts. Use when the user says "review this PR", "review my changes", "look at PR 12", or before merging.
argument-hint: "[PR number | branch name | blank for the working diff]"
---

# PR review

An **orchestrator, not a bug hunter.** Correctness is delegated to the built-in reviewers; this skill adds the repo-specific layer, the contract-sync checks, and the honesty requirements.

Read `.claude/rules/pr-review.md` and use `references/repo-checklist.md`.

**Establish what the automation covers before reviewing:** `grep -l 'pull_request' .github/workflows/*` and check which test directories hold real tests. If nothing gates PRs, **this review is the only gate** — say so. Never write "LGTM, CI green" without a green run for this commit.

## 1. Resolve the target

| Argument | Commands |
|---|---|
| PR number | `gh pr view <n> --json title,body,headRefName,files` then `gh pr diff <n>` |
| branch name | `git diff <default-branch>...<branch>` and the same with `--stat` |
| blank | `git diff` plus `git diff --cached`; if both empty, `git diff <default-branch>...HEAD` |

State the target and the diff size before reviewing.

## 2. Delegate correctness

- Run the built-in **`/code-review`** on the diff. Effort `high` when the diff touches auth, guardrails, persistence, or infrastructure; `medium` otherwise.
- Run the built-in **`/security-review`** when the diff touches the auth module, the OAuth/session module, the guardrails module, token handling, CORS, permissions/IAM, or the WAF/edge rules.
- **Consume their findings. Do not independently re-derive correctness bugs** — that wastes tokens and produces duplicate, differently-worded versions of the same issue.

## 3. Apply the repo checklist

Walk `references/repo-checklist.md`: the hard-fail greps, then the contract-sync table. These are the failures the generic reviewers do not know to look for because they are conventions of this codebase, not language-level defects.

## 4. Grill the riskiest hunk

Run the `grilling` skill on the single hunk with the most blast radius. One hunk, not the whole diff.

## 5. Verification honesty

Ask, and record the answer:

- What did the author actually run? A request against the endpoint? A real conversation turn? Which test suite?
- What is untested, and what would the cheapest real test be?

If the PR body claims verification with no command named, that is a **Should fix** on its own.

## 6. Deliver

- Severity ladder: **Blocker** (correctness, security, data loss) / **Should fix** / **Nit**, nits capped at five.
- Every finding carries `file:line` and a concrete failure scenario — not a category name.
- Zero blockers ⇒ say so plainly. Do not manufacture concerns.
- Summary under ~200 words, details below.
- **Show the review text and get a go-ahead before posting:**

```bash
gh pr review <n> --comment -F -          # or --request-changes -F -
```

- Never merge without the author's explicit go-ahead.
