# OpenSpec Series for bb

Commission delivery once. The orchestrator prepares one pull request at a time, fixes CI and review findings and invites you to review as soon as agent work is complete. Review on GitHub, follow up in [bb](https://getbb.app/) or simply merge. After verifying the merge and base checks the orchestrator starts the next change automatically.

| Skill | When to use it | What you get |
| --- | --- | --- |
| [`/openspec-plan-series`](skills/openspec-plan-series/SKILL.md) | Plan one PR or justify a split into independent changes. | A private checklist with dependencies, acceptance tests, exclusions and a handoff for another thread. |
| [`/openspec-deliver-series`](skills/openspec-deliver-series/SKILL.md) | Execute an agreed plan or resume an interrupted series. | A coordinator that assigns workers, tracks evidence, handles review feedback and verifies each merge. |

A single PR gets the full delivery workflow. For just one operation such as writing a proposal or checking an implementation, use the corresponding native [OpenSpec](https://github.com/Fission-AI/OpenSpec) skill.

## Install both skills

Review the source before installation. bb plugins run with full trust. This package has no npm dependencies. Its [server entry](server.ts) registers no hooks. bb reads the two skill folders from [package.json](package.json). Installing the package starts no workers or watchers.

From a terminal connected to your bb server, run

```sh
bb plugin install https://github.com/dimiboi/bb-openspec-series
bb skill list
```

Check for `openspec-plan-series` and `openspec-deliver-series`. Open a fresh thread in the project you want to work on and type `/openspec-`. If discovery differs by project, run `bb skill list --project "$BB_PROJECT_ID" --environment "$BB_ENVIRONMENT_ID"` inside that thread. Project and user skills with the same names take precedence over plugin skills. Check their source before troubleshooting an older version. After an update run `bb skill list --project "$BB_PROJECT_ID" --environment "$BB_ENVIRONMENT_ID" --json` in the target checkout. Compare the selected `filePath` and the adjacent references and scripts with this revision. Update the intended source or remove a stale override deliberately. Verify the actual loaded path in a fresh thread before relying on the new behavior.

The GitHub URL tracks the default branch. Review changes before running `bb plugin update openspec-series`. To pin a reviewed revision, install with `bb plugin install git:https://github.com/dimiboi/bb-openspec-series.git@COMMIT_SHA`, replacing `COMMIT_SHA` with the full commit ID.

### Project-only installation

To use just the [Agent Skills](https://agentskills.io/specification) files, copy the complete skill directories into a target project's `.bb/skills/`. Run this from the target repository on a POSIX host. The example uses a temporary checkout and stops if either destination exists.

```sh
(
  set -eu
  source_dir=$(mktemp -d)
  git clone --depth 1 https://github.com/dimiboi/bb-openspec-series.git "$source_dir"
  mkdir -p .bb/skills
  for name in openspec-plan-series openspec-deliver-series; do
    if [ -e ".bb/skills/$name" ] || [ -L ".bb/skills/$name" ]; then
      echo "Already exists: .bb/skills/$name" >&2
      exit 1
    fi
  done
  cp -R "$source_dir/skills/openspec-plan-series" "$source_dir/skills/openspec-deliver-series" .bb/skills/
)
```

Review and commit those directories in the target project if workers need them in fresh worktrees. For a server-wide file installation, copy them under the bb server's `<dataDir>/skills/` instead. See [bb skill discovery](https://github.com/get-bb/bb/blob/main/docs/configuration.md#skills). The separate `bb skill install` command requires a skills.sh registry ID. The GitHub installation above works independently of registry listing.

## Before you start

“Plan edits to this OpenSpec plugin” is an ordinary development request. If a series skill was picked automatically and the checkout has no OpenSpec project, it quietly steps aside. Asking for `/openspec-plan-series` or `/openspec-deliver-series` explicitly in that checkout gives you a choice of initializing the project, selecting an existing store or continuing without OpenSpec. Neither skill initializes a project on its own.

Both skills check the target before starting a series. A resolved root with zero changes is valid. If a selected or declared store cannot be resolved, fix the configuration before continuing. On resume, a missing or changed root requires reconciliation with the saved series.

- **Planning** needs a bb thread with a checkout and an initialized OpenSpec project or selected store. Install the OpenSpec CLI and the native OpenSpec skills for your provider. Confirm `openspec list --json` resolves the intended root.
- **Delivery** also needs Git, an agreed base branch, the repository's test tools and access to its PR and CI system. Use a CLI supporting artifact, apply and archive instructions and the native sync procedure. For child workers, check provider access, capacity and permission to create managed worktrees.
- **Separate stores** can write outside the application worktree. Confirm which checkout owns each change and how it will be reviewed. If one PR cannot cover the required writes, revise the plan before changing the store.
- **Model selection** is up to the orchestrator. It chooses from the available provider catalog within your limits. The [optional helper](skills/openspec-deliver-series/scripts/roles.py) can suggest models from catalog descriptions. See [worker selection](skills/openspec-deliver-series/references/workers.md) for provider and capability checks.
- **Automatic GitHub.com monitoring** uses a POSIX host, private thread storage, Python 3 and authenticated GitHub CLI with check suite events in `gh event listen --help` and read access to checks, statuses, Actions and feedback. The bb CLI must support scheduling and rescheduling messages to the owning thread. See [monitor setup and recovery](skills/openspec-deliver-series/references/handoff.md) for alternatives and limits.

Development checks used bb 0.52.0, OpenSpec 2.3.0, Python 3.12 and GitHub CLI 2.106.1 on Linux. Check feature availability on your own host.

## Example workflow

### Plan

> /openspec-plan-series Add opt-in JSON export to our CLI and support importing that format. Preserve the default output. Save a private plan. Planning only.

Start with one PR, including tests and docs. Split only when there is a specific benefit such as independently validating a risky format with consumers before building the importer. The [plan](skills/openspec-plan-series/assets/series.md) should explain what would be lost by combining those changes. Planning grants no authority to implement or publish.

### Deliver

Continue in the same thread or attach the reviewed plan to a new one. A path in another thread's storage may be inaccessible.

> /openspec-deliver-series Deliver the agreed plan through the final verified human merge. Act as the orchestrator. Use a fresh managed worktree per change. I request bb child threads on the current provider for one reusable writer per change and separate reviewers for proposal review, implementation verification and final PR review. Reviewers have read-only checkout access. Use your judgment to choose the model and reasoning effort for each assignment within my limits. Return repairs to the writer. Keep decisions, branch and PR publication and monitoring with the parent. Do not substitute native subagents or allow further delegation. Handle in-scope planning, revisions, implementation, checks, sync and archive, topic pushes, CI repairs, review fixes and replies. For each draft PR, use a dedicated independent bb reviewer thread. Coordinate with any other verified originating bb reviewers, including separately started threads. Return repairs to the same reviewers until each clears the final revision. Keep proposal and Verify reviews private. Once published, use the PR as the source of truth for review. I authorize each assigned PR reviewer to post one comment-only GitHub review per round, with new findings inline and a verdict even when clear. Have the parent reply with evidence and resolve verified discussions across the PR, including human and mixed discussions unless explicitly reserved. Leave approval and merging to me. Monitor automatically, including recovery wakes and base checks. Have the parent open a draft and keep it in draft while agents work. Once workers settle, all assigned reviewers clear the current revision, all feedback is addressed with zero unresolved discussions and all checks due in draft pass, mark it ready and invite me to review immediately. Tell me what still blocks merge. Return it to draft before renewed work and invite me back after rechecking. Confirm merge eligibility separately if it comes later. Report real decisions, blockers and final completion. Continue after each verified merge without a resume message.


The planner proposes this arrangement for full delivery. Sending the request authorizes the workers. The parent chooses a model and effort for each role from the available catalog, keeps the writer across fixes and hands each review to an independent bb thread. Native subagents cannot fill those assignments. To keep implementation in the parent, ask for **reviewers only**. For **local only**, specify the checkout and independent review path. The [handoff template](skills/openspec-plan-series/assets/series.md) covers both alternatives. Resuming a series keeps its existing permissions.

Full delivery includes preparation, revisions, independent checks, implementation, sync and archive. The [delivery procedure](skills/openspec-deliver-series/references/delivery.md) uses native OpenSpec instructions directly. Corrections within the agreed outcome proceed automatically. Explicit interactive workflows, project approval rules, permission limits and lifecycle decisions still apply. The coordinator asks about consequential choices and genuine blockers.

For a narrower request, specify the limit, for example “Stop at the first draft. No monitoring or review replies.” Agents never approve or merge. Human merges count as approval only under the repository's policy.

### When human testing matters

The planner prefers repeatable automated checks. A usability suggestion normally becomes an optional observation after merge. When a person must supply evidence, the plan identifies why, who can provide it and when it is due. Here’s how the coordinator could ask about a trial whose timing you control.

> The browser test confirmed that submitting an answer resumes delivery. We still don’t know whether someone can find the question unaided. The agreed trial is keeping the PR in draft. I recommend testing after merge if you can accept that uncertainty. Would you prefer to do that or arrange a tester now?

“Defer for now” keeps the original deadline. “I’ll test after merge” moves that trial to a follow-up when policy and the agreed product requirements allow. The coordinator updates the plan and affected PR claims without marking an unrun test as passed.

### Review and continue

Proposal and Verify reviews stay private. Once a draft exists, the PR is the source of truth for review. Give it enough context to review from scratch, including intent, constraints, test evidence and known limitations. The [PR reviewer](skills/openspec-deliver-series/references/workers.md) reads the current description, diff, checks, prior reviews and discussions on every round. Under the example request each assigned reviewer submits a GitHub comment-only review on the exact commit, even for a clean round. New findings go inline where possible. A clear verdict is independent feedback and grants no GitHub approval.

The orchestrator routes fixes to the writer, publishes the repairs and sends the updated PR back to the same reviewer. The parent replies in each discussion with the fix commit and test evidence, then resolves it only after independent verification. The reviewer retests the findings and looks for regressions across the whole change. This repeats in draft until the reviewer clears the current revision. Required human approvals still apply.

When another bb thread posts findings, the orchestrator matches the GitHub review receipt to the original thread and brings it back for re-review. A shared login cannot identify a reviewer. The example authorizes verified resolution across the PR. You can explicitly keep reviews private in bb or reserve all discussion resolution for yourself. Existing requests keep their original limits.

**Draft** means work is ongoing or blocked. A green build alone cannot finish an agent assignment, resolve a discussion or supply missing verification. If the parent needs your help, it tells you what is missing and how to unblock it.

**Ready for review** means you can take a look. The parent removes draft status and invites you as soon as the review prerequisites pass. You might still need to run an agreed acceptance test or approve the change. Some checks or automated reviews start only at promotion. The invitation lists those outstanding items. If work reopens, the parent returns the PR to draft before repairs and invites you back after verification.

**Ready to merge** means the remaining requirements have passed and GitHub confirms merge eligibility. You get one combined message when both milestones coincide. Otherwise the parent follows up when you can merge. To stop earlier, ask to stop at the human review invitation. Device alerts depend on your bb settings.

The [watcher](skills/openspec-deliver-series/scripts/watch.py) listens for reviews, state changes, conflicts, pushes and completed check suites. Periodic reads catch comments, edits and missed events. The orchestrator checks actual results and re-arms after each wake. After merge it monitors checks on the landed commit separately. No recurring model loop runs while waiting.

With recovery enabled the watcher maintains one scheduled bb message, released on change or due if the watcher disappears. Recovery depends on bb retaining and dispatching that message and the host becoming available. If scheduling or delivery cannot be verified, the orchestrator reports the gap. To recover manually:

> /openspec-deliver-series Resume from the plan and tracker under the original limits. Reconcile current workers, PR, archive and outstanding wakes before continuing.

The [tracker](skills/openspec-deliver-series/assets/state.md) keeps the last verified revision, ownership, notification and next action across interruptions.

Keep plans, trackers, provider output, watcher files and terminal logs in private storage. These can contain internal identifiers, branch names and review metadata. Share only the evidence intended for the PR.

## Development

The canonical sources are in `skills/`. The `.bb/skills` link lets bb discover them in this checkout. The plugin and project-copy instructions use the source directories directly.

```sh
bb plugin build .
python3 -B -m unittest discover -s tests -v
```

The offline tests check packaging, critical workflow instructions, model selection and watcher behavior with simulated GitHub and bb operations. They do not publish PRs or validate live CI. When changing a protected instruction, review the corresponding test and use the [behavioral scenarios](tests/workflow-evals.md) to check agent decisions and side effects separately.

[MIT license](LICENSE)
