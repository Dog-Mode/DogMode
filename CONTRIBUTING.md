# Contributing to DogMode

Use the [DogMode Kanban](https://github.com/orgs/Dog-Mode/projects/2) to track work in this repository
and every service repository. Each service's `AGENTS.md` defines its own code conventions.

## Before starting work

1. Find the existing issue before creating another. Tasks must be repository issues, never project
   drafts. Shared planning belongs in `Dog-Mode/DogMode`; service-specific work belongs in its repo.
2. Keep the scope small and independently verifiable. Describe the outcome, acceptance criteria,
   dependencies, verification and expected failure behavior. Split large work before implementation.
3. In the issue sidebar, open **Assignees** and assign yourself if you own the work, or the agreed
   developer. A name in the description does not set the assignee. Confirm the owner is visible.
4. Under **Projects**, add the issue to DogMode Kanban, select its existing **Workstream**, and set
   **Status → In Progress** before implementation, configuration or infrastructure changes.

Unclaimed work may stay Todo until someone takes responsibility. Do not start unassigned work.

## Keep the board accurate

| Status | Meaning |
| --- | --- |
| Todo | Planned work that has not started. |
| In Progress | An assigned developer is working on it, or delivery is awaiting merge. |
| Done | All agreed criteria are verified, delivery PRs are merged, and the issue is closed as completed. |

Keep follow-ups on the same issue and update its acceptance criteria when an agreed scope changes.
Record blockers, dependencies and the next step on the issue; blocked work stays In Progress.
Keep active work small and make coherent checkpoint commits as verified slices are completed.

## Before opening a PR

- Complete and verify every agreed acceptance criterion. Record actual commands, outcomes, skipped
  checks and relevant limits. Do not open a partial or draft PR for unfinished work. Task-specific
  exceptions require explicit agreement; the existing F5 exception is recorded in the
  [pipeline rules](.codex/rules/pipeline.md).
- Keep each PR focused. Explain the resulting behavior and how it was checked. Review the diff for
  secrets, unrelated changes and contract/documentation updates.
- Confirm the issue has an assignee and remains In Progress. Use the PR checklist provided by the
  repository; for service repos without one, use the [shared checklist](.github/pull_request_template.md).

## Link the PR through Development

After creating the completed-work PR, link it before requesting review or merging:

1. Open the issue and click **Development** in the right sidebar.
2. Select the repository containing the PR, choose the PR, and click **Apply**. This also works when
   the issue is in DogMode and the implementation PR is in a service repository.
3. Verify the PR appears under **Development**, then check the PR's Kanban checklist.

Use this native relationship for delivery tracking. A pasted URL or a comment alone does not create
the relationship. Comments are for discussion, decisions and blockers.

For an issue with several explicitly agreed delivery PRs, link every applicable PR and check the
whole issue's criteria before closing it. GitHub can close linked issues on merge; verify that this
matches the actual delivery rather than assuming an automatic status change means completion.

## Finish the task

Merge only after the required review and checks for that repository are satisfied. For service
integration, merge service PRs first, then update the parent gitlinks to commits on the services'
`origin/main`; verify the combination with Compose before the parent pointer commit.

After delivery, verify the issue is **closed as completed**, its card is **Done**, its assignee is
retained and its PRs remain visible under **Development**. Check the board after linking or merging:
project automation can change the status. Tasks without PR delivery become Done after the agreed
deliverable is complete and verified.

## Review checklist

- [ ] The issue exists in DogMode Kanban and has the confirmed developer assigned.
- [ ] Scope and verification satisfy all agreed acceptance criteria.
- [ ] The PR is visible under the issue's Development section.
- [ ] The issue stays In Progress until delivery; Done and closed are checked after merge.

The [DogMode PR template](.github/pull_request_template.md) applies to this repository. Service repos
have their own templates; they do not inherit files from the parent repository. These checklists are
human checks, not an automated merge gate.

References: [GitHub Projects practices](https://docs.github.com/en/issues/planning-and-tracking-with-projects/learning-about-projects/best-practices-for-projects),
[assigning issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/assigning-issues-and-pull-requests-to-other-github-users),
and [linking PRs to issues](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue).
