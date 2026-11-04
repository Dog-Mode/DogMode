# gh cookbook

Resolve the repo and default branch first — `gh repo view --json nameWithOwner,defaultBranchRef`. Below, `<base>` is that default branch.

## Pull requests

```bash
gh pr list --limit 10 --json number,title,headRefName,isDraft
gh pr view <n>                                    # human-readable
gh pr view <n> --json title,body,state,mergeable,reviewDecision,files
gh pr diff <n>
gh pr diff <n> --name-only
gh pr checks <n>
gh pr create --base <base> --head <branch> --title "<subject>" --body-file -
gh pr review <n> --comment -F -                   # body on stdin
gh pr review <n> --request-changes -F -
gh pr review <n> --approve
gh pr merge <n> --squash --delete-branch           # needs an explicit go-ahead
```

**`gh pr checks` returning nothing means no workflow is triggered by `pull_request`** — that is a fact about the repo, not a CLI failure. Confirm with `grep -l 'pull_request' .github/workflows/*`. If nothing matches, your review is the only gate; say so rather than implying checks are pending.

## Workflow runs

```bash
gh workflow list
gh workflow view <file.yml>                       # triggers and inputs — read before dispatching
gh run list --limit 10
gh run list --workflow=<file.yml> --limit 5
gh run view <id>
gh run view <id> --log-failed                     # go here first for a failure
gh run view <id> --job <job-id> --log
gh run watch <id>
gh run rerun <id> --failed                        # go-ahead required
gh workflow run <file.yml> -f <input>=<value>     # go-ahead required
```

Before any `gh workflow run`, classify the workflow: read-only check · deploy · infrastructure apply · teardown. The last three need explicit approval. **Never fill in a workflow's destructive confirmation input yourself** — print the command for the user to run.

## Secrets and variables

Names only — never values.

```bash
gh secret list
gh variable list
gh variable list --env <environment>
gh secret list --env <environment>
```

Preferred write path: the repo's own secret-provisioning script reading from a gitignored env file. Do not hand-roll `gh secret set` with a value on the command line — it lands in shell history and in this transcript.

## Issues and misc

```bash
gh issue list --limit 20
gh issue view <n>
gh issue create --title "<t>" --body-file -
gh api repos/{owner}/{repo}/branches/<base>/protection   # read-only probe
gh auth status
```
